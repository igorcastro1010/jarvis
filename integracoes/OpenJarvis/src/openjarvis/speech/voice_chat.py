"""Encaminha conversa de voz à rota existente, limitada ao motor Ollama local."""

import asyncio
import os

import httpx


class LocalChatAdapter:
    def __init__(self, app, loop, *, environment=None, timeout=180):
        self._app, self._loop, self._timeout = app, loop, timeout
        self._environment = os.environ if environment is None else environment

    def _model(self):
        from jarvis.network_policy import loopback_proxy_safe
        from openjarvis.engine.ollama import OllamaEngine
        from openjarvis.security.guardrails import GuardrailsEngine
        from openjarvis.server.cloud_router import is_cloud_model
        from openjarvis.telemetry.instrumented_engine import InstrumentedEngine

        engine = self._app.state.engine
        agent = getattr(self._app.state, 'agent', None)
        if agent is not None and getattr(agent, '_engine', None) is not engine:
            raise ValueError('O agente usa outro motor')
        while isinstance(engine, (GuardrailsEngine, InstrumentedEngine)):
            engine = engine._engine if isinstance(engine, GuardrailsEngine) else engine._inner
        model = getattr(self._app.state, 'model', '')
        if (getattr(engine, 'engine_id', None) != OllamaEngine.engine_id
                or getattr(engine, '_host', None) != 'http://127.0.0.1:11434'
                or not isinstance(model, str) or not model.strip()
                or is_cloud_model(model) or model.casefold().endswith(':cloud')
                or not loopback_proxy_safe(self._environment)):
            raise ValueError('Conversa de voz exige Ollama local sem proxy externo')
        return model

    def __call__(self, text, history):
        model = self._model()
        messages = [*history, {'role': 'user', 'content': text}]
        if (not text.strip() or len(messages) > 9
                or any(m.get('role') not in ('user', 'assistant')
                       or not isinstance(m.get('content'), str) for m in messages)):
            raise ValueError('Histórico de voz inválido')
        if not self._loop.is_running():
            raise RuntimeError('Servidor OpenJarvis indisponível')
        future = asyncio.run_coroutine_threadsafe(self._request(model, messages), self._loop)
        try:
            return future.result(timeout=self._timeout)
        except BaseException:
            future.cancel()
            raise

    async def _request(self, model, messages):
        key = getattr(self._app.state, 'api_key', '')
        headers = {'Authorization': f'Bearer {key}'} if key else {}
        transport = httpx.ASGITransport(app=self._app, client=('127.0.0.1', 0))
        async with httpx.AsyncClient(transport=transport, base_url='http://openjarvis.local') as client:
            response = await client.post('/v1/chat/completions', headers=headers,
                                         json={'model': model, 'messages': messages, 'stream': False})
            response.raise_for_status()
            content = response.json()['choices'][0]['message']['content']
            if not isinstance(content, str) or not content.strip():
                raise ValueError('Resposta de voz vazia')
            return content
