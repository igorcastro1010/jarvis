import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'integracoes' / 'OpenJarvis' / 'src'))
from openjarvis.connectors.obsidian import ObsidianConnector
from openjarvis.server import connectors_router
from jarvis.obsidian_memory import ConnectedObsidianMemory
from unittest.mock import MagicMock


class ConnectedMemoryTests(unittest.TestCase):
    def test_openjarvis_route_uses_the_connected_vault(self):
        from fastapi.testclient import TestClient
        from openjarvis.core.config import JarvisConfig
        from openjarvis.server.app import create_app
        with tempfile.TemporaryDirectory() as root, patch.dict(connectors_router._instances, {}, clear=True):
            connectors_router._instances['obsidian'] = ObsidianConnector(root)
            memory = ConnectedObsidianMemory()
            memory.remember('Agenda fictícia azul', project='alfa', category='tarefas')
            memory.remember('Agenda fictícia verde', project='beta', category='tarefas')
            engine = MagicMock()
            engine.engine_id = 'ollama'
            engine._host = 'http://127.0.0.1:11434'
            engine.generate.return_value = {'content': 'ok', 'usage': {}, 'model': 'teste', 'finish_reason': 'stop'}
            config = JarvisConfig()
            config.security.enabled = False
            config.analytics.enabled = False
            config.traces.enabled = False
            config.agent.context_from_memory = True
            app = create_app(engine, 'teste', config=config, scoped_memory=memory)
            response = TestClient(app).post('/v1/chat/completions', json={'model': 'teste', 'jarvis_project': 'alfa',
                'messages': [{'role': 'user', 'content': 'Qual a agenda fictícia?'}]})
            self.assertEqual(response.status_code, 200)
            prompt = str(engine.generate.call_args.args[0])
            self.assertIn('azul', prompt)
            self.assertNotIn('verde', prompt)

    def test_only_connected_vault_and_current_scope_are_used(self):
        with tempfile.TemporaryDirectory() as first, tempfile.TemporaryDirectory() as second:
            memory = ConnectedObsidianMemory()
            with patch.dict(connectors_router._instances, {}, clear=True):
                with self.assertRaises(ValueError): memory.search('painel', project='alfa')
                connectors_router._instances['obsidian'] = ObsidianConnector(first)
                ident = memory.remember('Painel fictício azul', project='alfa')
                self.assertEqual(ident, memory.remember('Painel fictício azul', project='alfa'))
                memory.remember('Painel fictício verde', project='beta')
                self.assertIn('azul', str(memory.search('painel', project='alfa')))
                self.assertNotIn('verde', str(memory.search('painel', project='alfa')))
                memory.correct(ident, 'Painel fictício amarelo', project='alfa')
                fresh = ConnectedObsidianMemory()
                self.assertIn('amarelo', str(fresh.search('painel', project='alfa')))
                self.assertNotIn('azul', str(fresh.search('painel', project='alfa')))
                connectors_router._instances['obsidian'] = ObsidianConnector(second)
                self.assertEqual(memory.search('painel', project='alfa'), [])
                connectors_router._instances['obsidian'].disconnect()
                with self.assertRaises(ValueError): memory.search('painel', project='alfa')


if __name__ == '__main__': unittest.main()
