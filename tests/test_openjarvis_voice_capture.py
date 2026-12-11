import struct
import sys
import threading
import unittest
import wave
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'integracoes' / 'OpenJarvis' / 'src'))
from openjarvis.speech.voice_capture import SpeechSegmenter, VoiceCapture


LOUD = struct.pack('<1024h', *([2000] * 1024))
QUIET = bytes(2048)


class VoiceCaptureTests(unittest.TestCase):
    def test_diagnostics_count_segments_and_wake_without_saving_text(self):
        delivered = threading.Event()
        class Stream:
            def __enter__(self): self.frames = iter([LOUD, LOUD, LOUD, QUIET, QUIET]); return self
            def __exit__(self, *_): pass
            def read(self, _): return next(self.frames), False
        class Backend:
            def transcribe(self, *_args, **_kwargs): return SimpleNamespace(text='Jarvis informação fictícia')
        def on_text(_): delivered.set(); return 'answer'
        capture = VoiceCapture(Backend(), on_text, stream_factory=Stream,
                               segmenter_factory=lambda: SpeechSegmenter(silence_chunks=2, min_speech_chunks=3))
        self.addCleanup(capture.close)
        capture.start()
        self.assertTrue(delivered.wait(3))
        capture.mute()
        data = capture.diagnostics
        self.assertGreaterEqual(data['blocks'], 5)
        self.assertGreaterEqual(data['above_threshold'], 3)
        self.assertGreaterEqual(data['segments'], 1)
        self.assertGreaterEqual(data['transcriptions'], 1)
        self.assertGreaterEqual(data['accepted'], 1)
        self.assertNotIn('informação fictícia', str(data))

    def test_segmenter_discards_noise_and_returns_bounded_wav_after_silence(self):
        detector = SpeechSegmenter(silence_chunks=2, min_speech_chunks=3, max_chunks=8)
        self.assertIsNone(detector.feed(LOUD))
        self.assertIsNone(detector.feed(QUIET))
        self.assertIsNone(detector.feed(QUIET))
        result = None
        for data in [LOUD, LOUD, LOUD, QUIET, QUIET]:
            result = detector.feed(data)
        self.assertIsNotNone(result)
        with wave.open(BytesIO(result)) as audio:
            self.assertEqual(audio.getframerate(), 16000)
            self.assertEqual(audio.getnchannels(), 1)
            self.assertLessEqual(audio.getnframes(), 8 * 1024)

    def test_mute_discards_transcription_that_finishes_late(self):
        started, release, stopped = threading.Event(), threading.Event(), threading.Event()
        received = []
        class Stream:
            def __enter__(self): self.frames = iter([LOUD, LOUD, LOUD, QUIET, QUIET]); return self
            def __exit__(self, *_): stopped.set()
            def read(self, _): return next(self.frames), False
        class Backend:
            def transcribe(self, audio, *, format, language):
                started.set(); release.wait(3)
                return SimpleNamespace(text='Jarvis teste')
        capture = VoiceCapture(Backend(), received.append, stream_factory=Stream,
                               segmenter_factory=lambda: SpeechSegmenter(silence_chunks=2, min_speech_chunks=3))
        self.addCleanup(capture.close)
        capture.start()
        self.assertTrue(started.wait(3))
        self.assertTrue(stopped.is_set())
        capture.mute()
        release.set()
        capture.close()
        self.assertEqual(received, [])
        self.assertEqual(capture.diagnostics['transcriptions'], 0)
        self.assertEqual(capture.diagnostics['accepted'], 0)


if __name__ == '__main__':
    unittest.main()
