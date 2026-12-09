import io
import struct
import sys
import threading
import unittest
import wave
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'integracoes' / 'OpenJarvis' / 'src'))
from openjarvis.speech.voice_playback import LocalVoicePlayback


def wav():
    output = io.BytesIO()
    with wave.open(output, 'wb') as audio:
        audio.setnchannels(1)
        audio.setsampwidth(2)
        audio.setframerate(16000)
        audio.writeframes(struct.pack('<1600h', *([100] * 1600)))
    return output.getvalue()


class PlaybackTests(unittest.TestCase):
    def test_plays_local_synthesis_on_own_stream(self):
        writes = []
        class Backend:
            backend_id = 'kokoro'
            def synthesize(self, text, **kwargs):
                self.call = (text, kwargs)
                return SimpleNamespace(audio=wav())
        class Stream:
            def __init__(self, **kwargs): self.kwargs = kwargs
            def __enter__(self): return self
            def __exit__(self, *_): pass
            def write(self, data): writes.append(bytes(data))
        backend = Backend()
        audio = LocalVoicePlayback(backend, 'pf_dora', stream_factory=Stream)('Olá')
        audio.wait()
        self.assertEqual(backend.call[1]['voice_id'], 'pf_dora')
        self.assertTrue(writes)

    def test_stop_while_synthesizing_prevents_playback(self):
        started, release = threading.Event(), threading.Event()
        streams = []
        class Backend:
            backend_id = 'kokoro'
            def synthesize(self, *_args, **_kwargs):
                started.set()
                release.wait(3)
                return SimpleNamespace(audio=wav())
        audio = LocalVoicePlayback(Backend(), 'pf_dora', stream_factory=lambda **kw: streams.append(kw))('teste')
        self.assertTrue(started.wait(3))
        audio.stop()
        release.set()
        audio.wait()
        self.assertEqual(streams, [])

    def test_refuses_nonlocal_tts(self):
        with self.assertRaises(ValueError):
            LocalVoicePlayback(SimpleNamespace(backend_id='openai_tts'), 'voz')


if __name__ == '__main__':
    unittest.main()
