import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'integracoes' / 'OpenJarvis' / 'src'))
from openjarvis.engine.multi import MultiEngine
from openjarvis.speech.voice_policy import local_voice_request


class Engine:
    def __init__(self, name, host): self.engine_id, self._host = name, host
    def list_models(self): return ['modelo:local']


class VoiceEnginePolicyTests(unittest.TestCase):
    def test_multi_engine_checks_actual_selected_engine_on_every_voice_request(self):
        local = Engine('ollama', 'http://127.0.0.1:11434')
        remote = Engine('remote', 'https://example.invalid')
        multi = MultiEngine([('ollama', local)])
        token = local_voice_request.set(True)
        try:
            self.assertIs(multi._engine_for('modelo:local'), local)
            multi._model_map['modelo:local'] = remote
            with self.assertRaises(ValueError): multi._engine_for('modelo:local')
        finally:
            local_voice_request.reset(token)
        self.assertIs(multi._engine_for('modelo:local'), remote)


if __name__ == '__main__':
    unittest.main()
