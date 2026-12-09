import tempfile
import os
import unittest
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
import subprocess
import sys
from pathlib import Path
from jarvis.memory import MemoryStore


class MemoryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.store = MemoryStore(self.root)

    def tearDown(self): self.tmp.cleanup()

    def test_hardlinked_note_is_not_indexed_or_reused_from_cache(self):
        ident = self.store.remember('calendario ficcional azul', project='alpha')
        self.assertEqual(len(self.store.search('calendario', project='alpha')), 1)
        note = next((self.root / 'Memoria Jarvis').rglob(f'{ident}.md'))
        os.link(note, self.root / 'copia-ficticia.md')
        self.assertEqual(self.store.search('calendario', project='alpha'), [])
        with self.assertRaises(ValueError):
            self.store.correct(ident, 'calendario ficcional verde', project='alpha')

    def test_index_database_cannot_be_a_hardlink(self):
        external = self.root / 'outro-indice.sqlite3'
        external.write_bytes(b'fixture')
        root = self.root / 'outro-cofre'
        root.mkdir()
        os.link(external, root / '.jarvis-indice.sqlite3')
        with self.assertRaises(ValueError):
            MemoryStore(root)
        self.assertEqual(external.read_bytes(), b'fixture')

    def test_equal_relevance_prefers_user_origin_then_recent_memory(self):
        from unittest.mock import patch
        from datetime import datetime, timezone
        with patch('jarvis.memory.datetime') as clock:
            clock.now.return_value = datetime(2026, 1, 1, tzinfo=timezone.utc)
            old = self.store.remember('calendario azul', project='alpha', origin='usuario')
            clock.now.return_value = datetime(2026, 1, 2, tzinfo=timezone.utc)
            recent = self.store.remember('calendario verde', project='alpha', origin='usuario')
            clock.now.return_value = datetime(2026, 1, 3, tzinfo=timezone.utc)
            inferred = self.store.remember('calendario vermelho', project='alpha', origin='inferencia')
        self.assertEqual([x['id'] for x in self.store.search('calendario', project='alpha')],
                         [recent, old, inferred])

    def test_persistence_dedup_and_project_isolation(self):
        a = self.store.remember('Usar azul no aplicativo', project='alpha', category='preferencias')
        self.assertEqual(a, self.store.remember('Usar azul no aplicativo', project='alpha', category='preferencias'))
        self.store.remember('Usar verde no aplicativo', project='beta', category='preferencias')
        fresh = MemoryStore(self.root)
        self.assertIn('azul', fresh.search('aplicativo', project='alpha')[0]['content'])
        self.assertNotIn('verde', str(fresh.search('aplicativo', project='alpha')))
        self.assertEqual(fresh.search('aplicativo'), [])

    def test_simultaneous_duplicate_writes_return_one_note(self):
        barrier = Barrier(8)
        def write(_):
            store = MemoryStore(self.root)
            barrier.wait(timeout=10)
            return store.remember('O cartão fictício é azul', project='alpha')
        with ThreadPoolExecutor(max_workers=8) as pool:
            ids = list(pool.map(write, range(8)))
        self.assertEqual(len(set(ids)), 1)
        self.assertEqual(len(self.store.search('cartão', project='alpha')), 1)

    def test_duplicate_writes_from_separate_processes(self):
        script = ('import sys; from jarvis.memory import MemoryStore; '
                  'store=MemoryStore(sys.argv[1]); input(); '
                  "print(store.remember('Nota fictícia concorrente', project='alpha'))")
        processes = [subprocess.Popen([sys.executable, '-X', 'utf8', '-c', script, str(self.root)],
                                     stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                     text=True, encoding='utf-8', creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
                     for _ in range(4)]
        try:
            for process in processes:
                process.stdin.write('iniciar\n'); process.stdin.flush()
            outputs = [process.communicate(timeout=25) for process in processes]
            for process, (_, error) in zip(processes, outputs):
                self.assertEqual(process.returncode, 0, error)
            self.assertEqual(len({out.strip() for out, _ in outputs}), 1)
            self.assertEqual(len(self.store.search('concorrente', project='alpha')), 1)
        finally:
            for process in processes:
                if process.poll() is None:
                    process.terminate()
                    process.wait(timeout=10)

    def test_correction_and_reversible_forget(self):
        entry = self.store.remember('A reunião é terça', project='alpha')
        self.store.correct(entry, 'A reunião é quarta', project='alpha')
        self.assertIn('quarta', self.store.search('reunião', project='alpha')[0]['content'])
        with self.assertRaises(ValueError): self.store.forget(entry, project='beta')
        self.store.forget(entry, project='alpha')
        self.assertEqual(self.store.search('reunião', project='alpha'), [])
        self.assertTrue(list((self.root / 'Arquivo').rglob('*.md')))

    def test_correction_cannot_duplicate_an_existing_note(self):
        first = self.store.remember('O uniforme é azul', project='alpha')
        second = self.store.remember('O uniforme é verde', project='alpha')
        with self.assertRaises(ValueError):
            self.store.correct(second, 'O uniforme é azul', project='alpha')
        self.assertEqual(len(self.store.search('uniforme', project='alpha')), 2)

    def test_rejects_credentials_and_path_traversal(self):
        with self.assertRaises(ValueError): self.store.remember('minha senha é 123456')
        with self.assertRaises(ValueError): self.store.remember('abc', project='../outro')
        self.assertEqual(self.store.search('senha'), [])

    def test_external_edit_updates_index(self):
        self.store.remember('O carro é vermelho')
        self.assertEqual(len(self.store.search('vermelho')), 1)
        path = next((self.root / 'Memoria Jarvis').rglob('*.md'))
        path.write_text(path.read_text(encoding='utf8').replace('vermelho', 'amarelo'), encoding='utf8')
        self.assertEqual(len(self.store.search('amarelo')), 1)
        self.assertEqual(self.store.search('vermelho'), [])

    def test_project_names_with_space_and_hyphen_do_not_collide(self):
        self.store.remember('O uniforme é amarelo', project='time azul')
        self.store.remember('O uniforme é roxo', project='time-azul')
        result = self.store.search('uniforme', project='time azul')
        self.assertEqual(len(result), 1)
        self.assertIn('amarelo', result[0]['content'])

    def test_forgetting_invalidates_derived_graph_for_scope(self):
        ident = self.store.remember('A cor é azul', project='alpha')
        graph = self.root / '.jarvis-grafos' / 'projeto-alpha' / 'graphify-out'
        graph.mkdir(parents=True)
        (graph / 'graph.json').write_text('{"old":true}', encoding='utf8')
        self.store.forget(ident, project='alpha')
        self.assertFalse(graph.exists())
        self.assertTrue(list((self.root / '.jarvis-grafos-invalidados').rglob('graph.json')))

    def test_new_note_invalidates_only_its_project_graph(self):
        graphs = self.root / '.jarvis-grafos'
        for scope in ('projeto-alpha', 'projeto-beta'):
            (graphs / scope / 'graphify-out').mkdir(parents=True)
        self.store.remember('Tarefa fictícia nova', project='alpha')
        self.assertFalse((graphs / 'projeto-alpha').exists())
        self.assertTrue((graphs / 'projeto-beta').exists())
