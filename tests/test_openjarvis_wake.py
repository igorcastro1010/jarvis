import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'integracoes' / 'OpenJarvis' / 'src'))
from openjarvis.speech.wake_session import WakeSession


class WakeSessionTests(unittest.TestCase):
    def test_recognition_variant_jervis_is_a_whole_wake_word(self):
        session = WakeSession()
        self.assertEqual(session.heard('superjervis', 0)[0], 'ignore')
        self.assertEqual(session.heard('Jervis diga olá', 1)[:2], ('answer', 'diga olá'))

    def test_wake_conversation_and_timeout(self):
        session = WakeSession(timeout_seconds=30)
        self.assertEqual(session.heard('conversa comum', 0), ('ignore', '', None))
        self.assertEqual(session.heard('Jarvis', 1)[:2], ('ready', ''))
        action, text, ticket = session.heard('como está o tempo?', 2)
        self.assertEqual((action, text, session.state), ('answer', 'como está o tempo?', 'processing'))
        self.assertTrue(session.speaking(ticket))
        self.assertTrue(session.finished(ticket, 4))
        self.assertEqual(session.state, 'listening')
        self.assertTrue(session.expire(35))
        self.assertEqual(session.state, 'waiting')

    def test_mute_interrupt_and_stale_results(self):
        session = WakeSession()
        action, _, first = session.heard('Jarvis explique isso', 1)
        self.assertEqual(action, 'answer')
        self.assertTrue(session.speaking(first))
        action, _, second = session.heard('Jarvis pare', 2)
        self.assertEqual(action, 'interrupt')
        self.assertNotEqual(first, second)
        self.assertFalse(session.finished(first, 3))
        session.mute()
        self.assertEqual(session.state, 'muted')
        self.assertEqual(session.heard('Jarvis', 4)[0], 'ignore')
        session.unmute()
        self.assertEqual(session.state, 'waiting')

    def test_word_boundary_and_explicit_end(self):
        session = WakeSession()
        self.assertEqual(session.heard('superjarvis', 1)[0], 'ignore')
        self.assertEqual(session.heard('jarvis', 2)[0], 'ready')
        self.assertEqual(session.heard('encerrar conversa', 3)[0], 'end')
        self.assertEqual(session.state, 'waiting')

    def test_late_speech_needs_a_new_wake_word_even_without_timer_poll(self):
        session = WakeSession(timeout_seconds=5)
        self.assertEqual(session.heard('jarvis', 1)[0], 'ready')
        self.assertEqual(session.heard('qual a hora?', 7)[0], 'ignore')
        self.assertEqual(session.state, 'waiting')


if __name__ == '__main__':
    unittest.main()
