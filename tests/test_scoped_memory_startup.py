import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'integracoes' / 'OpenJarvis' / 'src'))
from openjarvis.cli.serve import _build_scoped_memory, _validate_scoped_memory_startup


class ScopedStartupTests(unittest.TestCase):
    def test_experimental_store_is_disabled_by_default(self):
        self.assertIsNone(_build_scoped_memory(False))
        self.assertEqual(type(_build_scoped_memory(True)).__name__, 'ConnectedObsidianMemory')

    def test_opt_in_requires_loopback_and_existing_security(self):
        _validate_scoped_memory_startup(False, '0.0.0.0', False)
        _validate_scoped_memory_startup(True, '127.0.0.1', True)
        with self.assertRaises(ValueError): _validate_scoped_memory_startup(True, '0.0.0.0', True)
        with self.assertRaises(ValueError): _validate_scoped_memory_startup(True, '127.0.0.1', False)


if __name__ == '__main__': unittest.main()
