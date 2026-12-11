import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from jarvis.openjarvis_autostart import launch


class AutostartTests(unittest.TestCase):
    def test_starts_existing_local_server_with_voice_and_no_window(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            exe = home / '.venv' / 'Scripts' / 'jarvis.exe'
            exe.parent.mkdir(parents=True)
            exe.touch()
            spawn = Mock()
            with patch.dict(os.environ, {'OPENJARVIS_CONTINUOUS_VOICE': '0'}), \
                 patch('jarvis.openjarvis_autostart.sys.executable', str(exe.parent / 'pythonw.exe')), \
                 patch('jarvis.openjarvis_autostart.importlib.util.find_spec', return_value=object()), \
                 patch('jarvis.openjarvis_autostart.port_in_use', return_value=False):
                self.assertTrue(launch(home, 'qwen2.5:3b', 8765, spawn=spawn))
                self.assertEqual(os.environ['OPENJARVIS_CONTINUOUS_VOICE'], '0')
            args, kwargs = spawn.call_args
            self.assertEqual(args[0], [str(exe), 'serve', '--host', '127.0.0.1', '--port', '8765',
                                      '--engine', 'ollama', '--model', 'qwen2.5:3b', '--agent', 'orchestrator'])
            self.assertEqual(kwargs['env']['OPENJARVIS_CONTINUOUS_VOICE'], '1')
            self.assertEqual(kwargs['creationflags'], getattr(__import__('subprocess'), 'CREATE_NO_WINDOW', 0))

    def test_refuses_missing_voice_module_or_occupied_port(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            exe = home / '.venv' / 'Scripts' / 'jarvis.exe'
            exe.parent.mkdir(parents=True)
            exe.touch()
            spawn = Mock()
            with patch('jarvis.openjarvis_autostart.sys.executable', str(exe.parent / 'pythonw.exe')):
                with patch('jarvis.openjarvis_autostart.importlib.util.find_spec', return_value=None):
                    with self.assertRaises(RuntimeError): launch(home, 'local', 8765, spawn=spawn)
                with patch('jarvis.openjarvis_autostart.importlib.util.find_spec', return_value=object()), \
                     patch('jarvis.openjarvis_autostart.port_in_use', return_value=True):
                    self.assertFalse(launch(home, 'local', 8765, spawn=spawn))
            spawn.assert_not_called()

    def test_refuses_to_check_another_python_environment(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            exe = home / '.venv' / 'Scripts' / 'jarvis.exe'
            exe.parent.mkdir(parents=True)
            exe.touch()
            with patch('jarvis.openjarvis_autostart.sys.executable', str(home / 'outro' / 'pythonw.exe')):
                with self.assertRaises(RuntimeError): launch(home, 'local', 8765, spawn=Mock())


if __name__ == '__main__':
    unittest.main()
