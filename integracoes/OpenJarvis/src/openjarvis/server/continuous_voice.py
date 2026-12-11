"""Ciclo de vida opcional da voz contínua no servidor existente."""

import asyncio
import ipaddress
import logging
import os
from urllib.parse import urlsplit

from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse


def _local_request(request, *, control=False):
    try:
        if request.client is None or not ipaddress.ip_address(request.client.host).is_loopback:
            raise ValueError
    except ValueError:
        raise HTTPException(status_code=403, detail='Controle disponível apenas localmente') from None
    origin = request.headers.get('origin')
    if origin:
        parsed = urlsplit(origin)
        if parsed.scheme not in ('http', 'https', 'tauri') or parsed.hostname not in (
            'localhost', '127.0.0.1', '::1', 'tauri.localhost'
        ) or parsed.username or parsed.password:
            raise HTTPException(status_code=403, detail='Origem não permitida')
    if control and request.headers.get('x-openjarvis-voice-control') != '1':
        raise HTTPException(status_code=403, detail='Cabeçalho de controle necessário')


def _runtime_factory(app, loop):
    from openjarvis.speech.kokoro_tts import KokoroTTSBackend
    from openjarvis.speech.voice_chat import LocalChatAdapter
    from openjarvis.speech.voice_playback import LocalVoicePlayback
    from openjarvis.speech.voice_runtime import VoiceRuntime

    speech = getattr(getattr(app.state, 'config', None), 'speech', None)
    backend = getattr(app.state, 'speech_backend', None)
    if (speech is None or getattr(speech, 'tts_backend', '') != 'kokoro'
            or getattr(backend, 'backend_id', '') != 'faster-whisper'):
        raise ValueError('Voz contínua exige Faster-Whisper e Kokoro locais')
    chat = LocalChatAdapter(app, loop)
    chat._model()  # Validar antes de abrir o microfone.
    tts = getattr(app.state, 'tts_backend', None)
    if getattr(tts, 'backend_id', None) != 'kokoro':
        tts = KokoroTTSBackend(device='cpu')
    playback = LocalVoicePlayback(tts, speech.voice_id, speed=speech.voice_speed)
    return VoiceRuntime(backend, chat, playback)


def install_continuous_voice(app, *, enabled=None, runtime_factory=_runtime_factory):
    if enabled is None:
        enabled = os.environ.get('OPENJARVIS_CONTINUOUS_VOICE', '') == '1'
    if not enabled:
        return
    app.state.continuous_voice = None
    app.state.continuous_voice_error = None

    @app.middleware('http')
    async def constrain_voice_engine(request: Request, call_next):
        from openjarvis.speech.voice_policy import local_voice_request
        is_voice = (request.url.path == '/v1/chat/completions'
                    and request.headers.get('x-openjarvis-local-voice') == '1')
        token = local_voice_request.set(is_voice)
        try:
            return await call_next(request)
        finally:
            local_voice_request.reset(token)

    @app.on_event('startup')
    async def start_continuous_voice():
        runtime = None
        try:
            runtime = runtime_factory(app, asyncio.get_running_loop())
            runtime.start()
            app.state.continuous_voice = runtime
        except Exception as exc:
            logging.getLogger('openjarvis.server').warning('Falha ao iniciar voz local: %s', exc)
            if runtime is not None:
                runtime.close()
            app.state.continuous_voice_error = 'Não foi possível iniciar a voz local.'

    @app.on_event('shutdown')
    async def stop_continuous_voice():
        runtime = app.state.continuous_voice
        if runtime is not None:
            runtime.close()

    def status():
        runtime = app.state.continuous_voice
        error = app.state.continuous_voice_error or (runtime.error if runtime else None)
        return {'state': 'error' if error else (runtime.state if runtime else 'muted'), 'error': error,
                'diagnostics': getattr(runtime, 'diagnostics', None) if runtime else None}

    @app.get('/v1/speech/continuous')
    async def voice_status(request: Request):
        _local_request(request)
        return JSONResponse(status(), headers={'Cache-Control': 'no-store'})

    @app.post('/v1/speech/continuous/{action}')
    async def voice_control(action: str, request: Request):
        _local_request(request, control=True)
        if action not in ('mute', 'unmute'):
            raise HTTPException(status_code=404, detail='Comando inválido')
        runtime = app.state.continuous_voice
        if runtime is None:
            raise HTTPException(status_code=503, detail='Voz local indisponível')
        getattr(runtime, action)()
        return JSONResponse(status(), headers={'Cache-Control': 'no-store'})
