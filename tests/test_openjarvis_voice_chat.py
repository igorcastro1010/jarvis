import asyncio
import sys
import threading
import unittest
from pathlib import Path
from types import SimpleNamespace

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'integracoes' / 'OpenJarvis' / 'src'))
from openjarvis.speech.voice_chat import LocalChatAdapter
from openjarvis.server.auth_middleware import AuthMiddleware


class LocalChatTests(unittest.TestCase):
    def setUp(self):
        self.app = FastAPI()
        self.app.state.engine = SimpleNamespace(engine_id='ollama', _host='http://127.0.0.1:11434')
        self.app.state.agent = None
        self.app.state.model = 'qwen3:8b'
        self.app.state.api_key = 'chave-ficticia'
        self.app.add_middleware(AuthMiddleware, api_key='chave-ficticia')
        self.requests = []
        @self.app.post('/v1/chat/completions')
        async def completion(request: Request):
            self.requests.append(await request.json())
            return JSONResponse({'choices': [{'message': {'content': 'resposta fictícia'}}]})
        self.loop = asyncio.new_event_loop()
        self.thread = threading.Thread(target=self.loop.run_forever, daemon=True)
        self.thread.start()

    def tearDown(self):
        self.loop.call_soon_threadsafe(self.loop.stop)
        self.thread.join(3)
        self.loop.close()

    def test_uses_existing_authenticated_chat_route_with_history(self):
        adapter = LocalChatAdapter(self.app, self.loop, environment={})
        self.assertEqual(adapter('pergunta', [{'role': 'assistant', 'content': 'anterior'}]), 'resposta fictícia')
        self.assertEqual(self.requests[0]['messages'][-1], {'role': 'user', 'content': 'pergunta'})
        self.assertEqual(self.requests[0]['messages'][0]['content'], 'anterior')

    def test_reaches_real_chat_route_with_fictitious_local_engine(self):
        from openjarvis.server.routes import router
        self.app.router.routes = [route for route in self.app.router.routes
                                  if getattr(route, 'path', '') != '/v1/chat/completions']
        self.app.include_router(router)
        self.app.state.engine.generate = lambda *_args, **_kwargs: {'content': 'resposta do motor fictício'}
        adapter = LocalChatAdapter(self.app, self.loop, environment={})
        self.assertEqual(adapter('teste', []), 'resposta do motor fictício')

    def test_guardrails_can_wrap_multi_engine_with_local_model(self):
        from openjarvis.engine.multi import MultiEngine
        from openjarvis.security.guardrails import GuardrailsEngine
        engine = self.app.state.engine
        engine.list_models = lambda: ['qwen3:8b']
        wrapped = GuardrailsEngine.__new__(GuardrailsEngine)
        wrapped._engine = MultiEngine([('ollama', engine)])
        self.app.state.engine = wrapped
        self.assertEqual(LocalChatAdapter(self.app, self.loop, environment={})('teste', []), 'resposta fictícia')

    def test_rejects_remote_engines_cloud_models_and_unsafe_proxy(self):
        for engine, model, env in [
            (SimpleNamespace(engine_id='ollama', _host='http://example.com:11434'), 'local', {}),
            (SimpleNamespace(engine_id='openai', _host='http://127.0.0.1:11434'), 'local', {}),
            (self.app.state.engine, 'gpt-4o', {}),
            (self.app.state.engine, 'modelo:cloud', {}),
            (self.app.state.engine, 'local', {'HTTP_PROXY': 'http://example.com'}),
        ]:
            with self.subTest(model=model, engine=engine.engine_id, env=env):
                self.app.state.engine, self.app.state.model = engine, model
                with self.assertRaises(ValueError):
                    LocalChatAdapter(self.app, self.loop, environment=env)('teste', [])
        self.assertEqual(self.requests, [])


if __name__ == '__main__':
    unittest.main()
