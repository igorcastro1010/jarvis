import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'integracoes' / 'OpenJarvis' / 'src'))
from fastapi.testclient import TestClient
from openjarvis.core.config import JarvisConfig
from openjarvis.server.app import create_app
from jarvis.memory import MemoryStore


class ScopedApiTests(unittest.TestCase):
    def test_unscoped_requests_preserve_native_memory_behavior(self):
        from openjarvis.memory.store import Fact
        engine = MagicMock()
        engine.generate.return_value = {'content': 'ok', 'usage': {}, 'model': 'teste', 'finish_reason': 'stop'}
        cfg = JarvisConfig()
        cfg.security.enabled = False
        cfg.analytics.enabled = False
        cfg.traces.enabled = False
        cfg.agent.context_from_memory = True
        memory = MagicMock()
        memory.list_facts.return_value = [Fact(text='Preferência fictícia por chá')]
        response = TestClient(create_app(engine, 'teste', config=cfg, memory_service=memory)).post(
            '/v1/chat/completions', json={'model': 'teste', 'messages': [{'role': 'user', 'content': 'preferência'}]})
        self.assertEqual(response.status_code, 200)
        self.assertIn('chá', str(engine.generate.call_args.args[0]))
        memory.list_facts.assert_called_once()

    def test_scoped_recall_after_app_restart_excludes_global_facts(self):
        with tempfile.TemporaryDirectory() as root:
            store = MemoryStore(root)
            ident = store.remember('O painel fictício é azul', project='alfa')
            store.remember('O painel fictício é verde', project='beta')
            engine = MagicMock()
            engine.engine_id = 'ollama'
            engine._host = 'http://127.0.0.1:11434'
            engine.generate.return_value = {'content': 'ok', 'usage': {}, 'model': 'teste', 'finish_reason': 'stop'}
            cfg = JarvisConfig()
            cfg.security.enabled = False
            cfg.analytics.enabled = False
            cfg.traces.enabled = False
            cfg.agent.context_from_memory = True
            global_memory = MagicMock()
            app = create_app(engine, 'teste', config=cfg, memory_service=global_memory,
                             scoped_memory=MemoryStore(root))
            response = TestClient(app).post('/v1/chat/completions', json={
                'model': 'teste', 'jarvis_project': 'alfa',
                'messages': [{'role': 'user', 'content': 'Qual a cor do painel fictício?'}],
            })
            self.assertEqual(response.status_code, 200, response.text)
            sent = str(engine.generate.call_args.args[0])
            self.assertIn('azul', sent)
            self.assertNotIn('verde', sent)
            global_memory.list_facts.assert_not_called()
            global_memory.submit.assert_not_called()
            store.correct(ident, 'O painel fictício é amarelo', project='alfa')
            response = TestClient(app).post('/v1/chat/completions', json={
                'model': 'teste', 'jarvis_project': 'alfa',
                'messages': [{'role': 'user', 'content': 'Qual a cor do painel fictício?'}],
            })
            self.assertEqual(response.status_code, 200)
            sent = str(engine.generate.call_args.args[0])
            self.assertIn('amarelo', sent)
            self.assertNotIn('azul', sent)
            self.assertNotIn('verde', sent)

    def test_scoped_request_without_store_is_rejected(self):
        engine = MagicMock()
        cfg = JarvisConfig()
        cfg.security.enabled = False
        cfg.analytics.enabled = False
        cfg.traces.enabled = False
        response = TestClient(create_app(engine, 'teste', config=cfg)).post('/v1/chat/completions', json={
            'model': 'teste', 'jarvis_project': 'alfa',
            'messages': [{'role': 'user', 'content': 'painel'}],
        })
        self.assertEqual(response.status_code, 503)
        engine.generate.assert_not_called()

    def test_scoped_rejects_history_tools_agent_and_other_engines(self):
        with tempfile.TemporaryDirectory() as root:
            cfg = JarvisConfig()
            cfg.security.enabled = False
            cfg.analytics.enabled = False
            cfg.traces.enabled = False
            engine = MagicMock()
            engine.engine_id = 'ollama'
            engine._host = 'http://127.0.0.1:11434'
            request = {'model': 'teste', 'jarvis_project': 'alfa',
                       'messages': [{'role': 'user', 'content': 'painel'}]}
            app = create_app(engine, 'teste', config=cfg, scoped_memory=MemoryStore(root))
            client = TestClient(app)
            history = {**request, 'messages': request['messages'] * 2}
            self.assertEqual(client.post('/v1/chat/completions', json=history).status_code, 400)
            self.assertEqual(client.post('/v1/chat/completions', json={**request, 'tools': [{'type': 'function'}]}).status_code, 409)
            engine.engine_id = 'other'
            self.assertEqual(client.post('/v1/chat/completions', json=request).status_code, 409)
            engine.engine_id = 'ollama'
            engine._host = 'http://192.0.2.1:11434'
            self.assertEqual(client.post('/v1/chat/completions', json=request).status_code, 409)
            engine._host = 'http://127.0.0.1:11434'
            app.state.agent = MagicMock()
            self.assertEqual(client.post('/v1/chat/completions', json=request).status_code, 409)
            engine.generate.assert_not_called()


if __name__ == '__main__':
    unittest.main()
