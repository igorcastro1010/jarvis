"""Valida modelos locais com áudio fictício; não abre microfone nem alto-falante."""
import io
import os
import wave

os.environ['HF_HUB_OFFLINE'] = '1'

import httpx
import numpy as np
from openjarvis.speech.faster_whisper import FasterWhisperBackend
from openjarvis.speech.kokoro_tts import KokoroTTSBackend
from openjarvis.speech.voice_capture import SpeechSegmenter
from openjarvis.speech.voice_chat import _loopback_proxy_safe
from openjarvis.speech.wake_session import WakeSession


def main():
    if not _loopback_proxy_safe(os.environ):
        raise RuntimeError('Proxy não permite garantir comunicação local')
    tts = KokoroTTSBackend(device='cpu')
    audio = tts.synthesize('Jarvis, quanto é dois mais dois?', voice_id='pf_dora', output_format='wav')
    with wave.open(io.BytesIO(audio.audio)) as stream:
        if (stream.getnchannels(), stream.getsampwidth(), stream.getframerate()) != (1, 2, 24000):
            raise RuntimeError('Formato de áudio inesperado')
        samples = np.frombuffer(stream.readframes(stream.getnframes()), dtype='<i2')
    pcm = np.interp(np.arange(0, len(samples), 1.5), np.arange(len(samples)), samples).astype('<i2').tobytes()
    frames = [pcm[i:i + 2048] for i in range(0, len(pcm), 2048)]
    frames[-1] = frames[-1].ljust(2048, b'\0')
    detector = SpeechSegmenter()
    segments = []
    for frame in frames + [bytes(2048)] * 18:
        segment = detector.feed(frame)
        if segment:
            segments.append(segment)
    transcriber = FasterWhisperBackend(model_size='base', device='cpu', compute_type='int8')
    session = WakeSession(timeout_seconds=60)
    for segment in segments:
        text = transcriber.transcribe(segment, format='wav', language='pt').text
        action, prompt, ticket = session.heard(text, 0)
        print(f'Transcrição sintética: {text} | ação: {action}', flush=True)
        if action != 'answer':
            continue
        response = httpx.post('http://127.0.0.1:8765/v1/chat/completions',
            headers={'X-OpenJarvis-Local-Voice': '1'},
            json={'model': 'qwen2.5:3b', 'messages': [{'role': 'user', 'content': prompt}], 'stream': False},
            timeout=90)
        response.raise_for_status()
        reply = response.json()['choices'][0]['message']['content']
        if not reply or not session.speaking(ticket):
            raise RuntimeError('A conversa não produziu resposta válida')
        spoken = tts.synthesize(reply, voice_id='pf_dora', output_format='wav')
        if not spoken.audio or not session.finished(ticket, 1) or not session.expire(62):
            raise RuntimeError('A conversa não retornou ao estado de espera')
        print(f'Resposta local: {reply}\nÁudio sintetizado: {len(spoken.audio)} bytes | estado: {session.state}')
        return
    raise RuntimeError('Palavra de ativação não reconhecida no áudio sintético')


if __name__ == '__main__':
    main()
