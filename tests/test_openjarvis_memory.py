import tempfile
import subprocess
import sys
import unittest
from pathlib import Path

from jarvis.memory import MemoryStore
from jarvis.openjarvis_memory import scoped_context


class ScopedContextTests(unittest.TestCase):
    def test_recall_in_a_new_process(self):
        with tempfile.TemporaryDirectory() as directory:
            MemoryStore(Path(directory)).remember('Calendário fictício na terça', project='alfa')
            script = ('import sys; from jarvis.memory import MemoryStore; '
                      'from jarvis.openjarvis_memory import scoped_context; '
                      "print(scoped_context(MemoryStore(sys.argv[1]), 'calendário', project='alfa'))")
            result = subprocess.run([sys.executable, '-X', 'utf8', '-c', script, directory], capture_output=True,
                                    text=True, encoding='utf-8', check=True)
            self.assertIn('terça', result.stdout)

    def test_restart_scope_correction_and_budget(self):
        with tempfile.TemporaryDirectory() as directory:
            store = MemoryStore(Path(directory))
            ident = store.remember('O projeto usa azul', project='alfa', category='preferencias')
            store.remember('O projeto usa verde', project='beta', category='preferencias')
            store.correct(ident, 'O projeto usa amarelo', project='alfa')
            result = scoped_context(MemoryStore(Path(directory)), 'projeto cor', project='alfa', max_chars=400)
            self.assertIn('amarelo', result)
            self.assertNotIn('verde', result)
            self.assertNotIn('azul', result)
            self.assertIn('informado pelo usuário', result)
            self.assertLessEqual(len(result), 400)

    def test_inference_is_identified_and_personal_scope_is_separate(self):
        with tempfile.TemporaryDirectory() as directory:
            store = MemoryStore(Path(directory))
            store.remember('A fruta parece madura', project='alfa', origin='inferencia')
            self.assertIn('inferência não confirmada', scoped_context(store, 'fruta', project='alfa'))
            self.assertEqual(scoped_context(store, 'fruta', project=None), '')


if __name__ == '__main__':
    unittest.main()
