import queue
import struct
import sys
import threading
import unittest
from pathlib import Path
from types import SimpleNamespace

from fastapi import FastAPI
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'integracoes' / 'OpenJarvis' / 'src'))
from openjarvis.server.continuous_voice import install_continuous_voice
from openjarvis.server.routes import router
from openjarvis.speech.voice_capture import SpeechSegmenter
from openjarvis.speech.voice_chat import LocalChatAdapter
from openjarvis.speech.voice_runtime import VoiceRuntime

LOUD = struct.pack('<1024h', *([2000] * 1024))
QUIET = bytes(2048)


class EndToEndVoiceTests(unittest.TestCase):
    def test_audio_reaches_real_chat_route_and_mute_stops_audio(self):
        frames = queue.Queue()
        speaking, stopped = threading.Event(), threading.Event()
        transcriptions, requests = [], []
        class Stream:
            def __enter__(self): return self
            def __exit__(self, *_): pass
            def read(self, _):
                try: return frames.get(timeout=.05), False
                except queue.Empty: return QUIET, False
        class Backend:
            def transcribe(self, audio, *, format, language):
                transcriptions.append((audio[:4], format, language))
                return SimpleNamespace(text='Jarvis pergunta fictícia')
        class Playback:
            def wait(self): stopped.wait(3)
            def stop(self): stopped.set()
        def play(text):
            self.assertEqual(text, 'resposta fictícia')
            speaking.set()
            return Playback()
        def generate(messages, **_kwargs):
            requests.append(messages)
            return {'content': 'resposta fictícia'}
        app = FastAPI()
        app.state.engine = SimpleNamespace(engine_id='ollama', _host='http://127.0.0.1:11434', generate=generate)
        app.state.agent, app.state.model, app.state.api_key = None, 'qwen3:8b', ''
        app.include_router(router)
        def factory(app, loop):
            return VoiceRuntime(Backend(), LocalChatAdapter(app, loop, environment={}), play,
                stream_factory=Stream,
                segmenter_factory=lambda: SpeechSegmenter(silence_chunks=2, min_speech_chunks=3))
        install_continuous_voice(app, enabled=True, runtime_factory=factory)
        with TestClient(app, client=('127.0.0.1', 1234)) as client:
            for frame in (LOUD, LOUD, LOUD, QUIET, QUIET): frames.put(frame)
            self.assertTrue(speaking.wait(5))
            self.assertEqual(transcriptions, [(b'RIFF', 'wav', 'pt')])
            self.assertTrue(requests)
            response = client.post('/v1/speech/continuous/mute', headers={'X-OpenJarvis-Voice-Control': '1'})
            self.assertEqual(response.json()['state'], 'muted')
            self.assertTrue(stopped.wait(3))


if __name__ == '__main__':
    unittest.main()
