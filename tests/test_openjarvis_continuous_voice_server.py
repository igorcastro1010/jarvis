import sys
import unittest
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'integracoes' / 'OpenJarvis' / 'src'))
from openjarvis.server.continuous_voice import install_continuous_voice


class Runtime:
    def __init__(self): self.state, self.error, self.closed = 'muted', None, False
    def start(self): self.state = 'waiting'
    def mute(self): self.state = 'muted'
    def unmute(self): self.state = 'waiting'
    def close(self): self.closed = True


class VoiceServerTests(unittest.TestCase):
    def test_voice_marker_reaches_engine_worker_and_blocks_remote_dispatch(self):
        from openjarvis.engine.multi import MultiEngine
        from openjarvis.server.routes import router
        calls = []
        class Remote:
            engine_id = 'remote'
            def list_models(self): return ['modelo:local']
            def generate(self, *_args, **_kwargs):
                calls.append(True)
                return {'content': 'não deve ser chamado pela voz'}
        app = FastAPI()
        app.state.engine = MultiEngine([('remote', Remote())])
        app.state.agent, app.state.model = None, 'modelo:local'
        app.include_router(router)
        install_continuous_voice(app, enabled=True, runtime_factory=lambda *_: Runtime())
        body = {'model': 'modelo:local', 'messages': [{'role': 'user', 'content': 'teste'}]}
        with TestClient(app, client=('127.0.0.1', 1234), raise_server_exceptions=False) as client:
            response = client.post('/v1/chat/completions', json=body,
                                   headers={'X-OpenJarvis-Local-Voice': '1'})
            self.assertEqual(response.status_code, 500)
            self.assertEqual(calls, [])
            self.assertEqual(client.post('/v1/chat/completions', json=body).status_code, 200)
            self.assertEqual(calls, [True])

    def test_opt_in_lifecycle_and_local_controls(self):
        app, runtime = FastAPI(), Runtime()
        install_continuous_voice(app, enabled=True, runtime_factory=lambda *_: runtime)
        with TestClient(app, client=('127.0.0.1', 1234)) as client:
            self.assertEqual(client.get('/v1/speech/continuous').json()['state'], 'waiting')
            self.assertEqual(client.post('/v1/speech/continuous/mute').status_code, 403)
            headers = {'X-OpenJarvis-Voice-Control': '1'}
            self.assertEqual(client.post('/v1/speech/continuous/mute', headers=headers).json()['state'], 'muted')
            self.assertEqual(client.post('/v1/speech/continuous/unmute', headers=headers).json()['state'], 'waiting')
            self.assertEqual(client.post('/v1/speech/continuous/unmute', headers={**headers, 'Origin': 'https://evil.example'}).status_code, 403)
        self.assertTrue(runtime.closed)

    def test_remote_client_cannot_control_or_inspect_microphone(self):
        app, runtime = FastAPI(), Runtime()
        install_continuous_voice(app, enabled=True, runtime_factory=lambda *_: runtime)
        with TestClient(app, client=('192.0.2.20', 1234)) as client:
            self.assertEqual(client.get('/v1/speech/continuous').status_code, 403)
            self.assertEqual(client.post('/v1/speech/continuous/mute', headers={'X-OpenJarvis-Voice-Control': '1'}).status_code, 403)

    def test_disabled_or_failed_initialization_never_opens_microphone(self):
        app = FastAPI()
        install_continuous_voice(app, enabled=False, runtime_factory=lambda *_: self.fail('executou'))
        with TestClient(app, client=('127.0.0.1', 1234)) as client:
            self.assertEqual(client.get('/v1/speech/continuous').status_code, 404)
        app = FastAPI()
        def fail(*_): raise ValueError('detalhe interno')
        install_continuous_voice(app, enabled=True, runtime_factory=fail)
        with TestClient(app, client=('127.0.0.1', 1234)) as client:
            result = client.get('/v1/speech/continuous').json()
            self.assertEqual(result['state'], 'error')
            self.assertNotIn('detalhe interno', str(result))
            self.assertEqual(client.post('/v1/speech/continuous/unmute', headers={'X-OpenJarvis-Voice-Control': '1'}).status_code, 503)


if __name__ == '__main__':
    unittest.main()
