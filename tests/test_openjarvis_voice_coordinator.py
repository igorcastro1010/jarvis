import sys
import threading
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'integracoes' / 'OpenJarvis' / 'src'))
from openjarvis.speech.voice_coordinator import VoiceCoordinator


class Playback:
    def __init__(self, block=False):
        self.stopped = False
        self.done = threading.Event()
        if not block:
            self.done.set()

    def stop(self):
        self.stopped = True
        self.done.set()

    def wait(self):
        self.done.wait(3)


class VoiceCoordinatorTests(unittest.TestCase):
    def test_unmute_clears_previous_processing_error(self):
        def fail(*_): raise RuntimeError('falha fictícia')
        coordinator = VoiceCoordinator(fail, lambda _: Playback(), clock=lambda: 1)
        self.addCleanup(coordinator.close)
        coordinator.accept_text('Jarvis teste', 0)
        coordinator.wait(3)
        self.assertIsNotNone(coordinator.error)
        coordinator.unmute()
        self.assertIsNone(coordinator.error)

    def test_continues_with_bounded_history_and_returns_to_waiting(self):
        calls = []
        def respond(text, history):
            calls.append((text, list(history)))
            return 'resposta fictícia'
        coordinator = VoiceCoordinator(respond, lambda _: Playback(), clock=lambda: 1)
        self.addCleanup(coordinator.close)
        self.assertEqual(coordinator.accept_text('Jarvis olá', 0), 'answer')
        coordinator.wait(3)
        self.assertEqual(coordinator.accept_text('mais detalhes', 2), 'answer')
        coordinator.wait(3)
        self.assertEqual(calls[1][1][0]['content'], 'olá')
        self.assertEqual(coordinator.state, 'listening')
        self.assertTrue(coordinator.expire(100))
        self.assertEqual(coordinator.state, 'waiting')

    def test_mute_during_inference_prevents_late_audio(self):
        entered = threading.Event()
        release = threading.Event()
        played = []
        def respond(text, history):
            entered.set()
            release.wait(3)
            return 'não deve ser reproduzido'
        coordinator = VoiceCoordinator(respond, lambda text: played.append(text), clock=lambda: 1)
        self.addCleanup(coordinator.close)
        coordinator.accept_text('Jarvis teste', 0)
        self.assertTrue(entered.wait(3))
        coordinator.mute()
        release.set()
        coordinator.wait(3)
        self.assertEqual(played, [])
        self.assertEqual(coordinator.state, 'muted')

    def test_new_session_after_timeout_does_not_reuse_previous_history(self):
        calls = []
        def respond(text, history):
            calls.append(list(history))
            return 'resposta'
        coordinator = VoiceCoordinator(respond, lambda _: Playback(), clock=lambda: 1, timeout_seconds=5)
        self.addCleanup(coordinator.close)
        coordinator.accept_text('Jarvis primeiro', 0)
        coordinator.wait(3)
        coordinator.accept_text('Jarvis novo assunto', 10)
        coordinator.wait(3)
        self.assertEqual(calls, [[], []])

    def test_voice_interrupt_stops_playback(self):
        playing = threading.Event()
        audio = Playback(block=True)
        def play(_):
            playing.set()
            return audio
        coordinator = VoiceCoordinator(lambda *_: 'resposta', play, clock=lambda: 1)
        self.addCleanup(coordinator.close)
        coordinator.accept_text('Jarvis oi', 0)
        self.assertTrue(playing.wait(3))
        self.assertEqual(coordinator.accept_text('Jarvis pare', 2), 'interrupt')
        coordinator.wait(3)
        self.assertTrue(audio.stopped)
        self.assertEqual(coordinator.state, 'listening')


if __name__ == '__main__':
    unittest.main()
