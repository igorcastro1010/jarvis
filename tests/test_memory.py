import tempfile
import unittest
from pathlib import Path
from jarvis.memory import MemoryStore


class MemoryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.store = MemoryStore(self.root)

    def tearDown(self): self.tmp.cleanup()

    def test_persistence_dedup_and_project_isolation(self):
        a = self.store.remember('Usar azul no aplicativo', project='alpha', category='preferencias')
        self.assertEqual(a, self.store.remember('Usar azul no aplicativo', project='alpha', category='preferencias'))
        self.store.remember('Usar verde no aplicativo', project='beta', category='preferencias')
        fresh = MemoryStore(self.root)
        self.assertIn('azul', fresh.search('aplicativo', project='alpha')[0]['content'])
        self.assertNotIn('verde', str(fresh.search('aplicativo', project='alpha')))
        self.assertEqual(fresh.search('aplicativo'), [])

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
