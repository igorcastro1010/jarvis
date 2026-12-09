import struct
import sys
import threading
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'integracoes' / 'OpenJarvis' / 'src'))
from openjarvis.speech.voice_capture import SpeechSegmenter
from openjarvis.speech.voice_runtime import VoiceRuntime

LOUD = struct.pack('<1024h', *([2000] * 1024))
QUIET = bytes(2048)


class VoiceRuntimeTests(unittest.TestCase):
    def test_capture_is_inactive_until_started(self):
        runtime = VoiceRuntime(None, lambda *_: None, lambda _: None)
        self.addCleanup(runtime.close)
        self.assertEqual(runtime.state, 'muted')

    def test_audio_is_transcribed_and_dispatched_only_after_wake_word(self):
        spoken = threading.Event()
        calls = []
        class Stream:
            def __enter__(self):
                self.frames = iter([LOUD, LOUD, LOUD, QUIET, QUIET])
                return self
            def __exit__(self, *_): pass
            def read(self, _): return next(self.frames), False
        class Backend:
            def transcribe(self, audio, *, format, language):
                self.args = (audio[:4], format, language)
                return SimpleNamespace(text='Jarvis teste')
        class Audio:
            def wait(self): spoken.set()
            def stop(self): pass
        backend = Backend()
        runtime = VoiceRuntime(backend, lambda text, history: calls.append((text, history)) or 'resposta',
                               lambda text: Audio(), stream_factory=Stream,
                               segmenter_factory=lambda: SpeechSegmenter(silence_chunks=2, min_speech_chunks=3))
        self.addCleanup(runtime.close)
        runtime.start()
        self.assertTrue(spoken.wait(3))
        runtime.mute()
        self.assertEqual(calls[0], ('teste', []))
        self.assertEqual(backend.args, (b'RIFF', 'wav', 'pt'))
        self.assertEqual(runtime.state, 'muted')

    def test_mute_invalidates_pending_transcription(self):
        entered, release = threading.Event(), threading.Event()
        calls = []
        class Stream:
            def __enter__(self): self.frames = iter([LOUD, LOUD, LOUD, QUIET, QUIET]); return self
            def __exit__(self, *_): pass
            def read(self, _): return next(self.frames), False
        class Backend:
            def transcribe(self, *args, **kwargs):
                entered.set()
                release.wait(3)
                return SimpleNamespace(text='Jarvis teste')
        runtime = VoiceRuntime(Backend(), lambda *args: calls.append(args), lambda _: None,
                               stream_factory=Stream,
                               segmenter_factory=lambda: SpeechSegmenter(silence_chunks=2, min_speech_chunks=3))
        self.addCleanup(runtime.close)
        runtime.start()
        self.assertTrue(entered.wait(3))
        runtime.mute()
        release.set()
        runtime.close()
        self.assertEqual(calls, [])
        self.assertEqual(runtime.state, 'muted')


if __name__ == '__main__':
    unittest.main()
