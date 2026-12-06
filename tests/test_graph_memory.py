import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from concurrent.futures import ThreadPoolExecutor, TimeoutError
from threading import Event
from jarvis.memory import MemoryStore
from jarvis.graph_memory import update_graph
from jarvis.openjarvis_memory import scoped_context
import json
import subprocess
import os


class GraphTests(unittest.TestCase):
    def test_extraction_does_not_inherit_api_credentials(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); store = MemoryStore(root / 'vault')
            store.remember('Projeto fictício', project='alpha')
            class Result: returncode = 0
            with patch.dict(os.environ, {'EXAMPLE_API_KEY': 'fake', 'EXAMPLE_SECRET': 'fake', 'EXAMPLE_PASSWORD': 'fake', 'EXAMPLE_ACCESS_KEY_ID': 'fake'}):
                with patch('jarvis.graph_memory.subprocess.run', return_value=Result()) as run:
                    update_graph(store, 'alpha', store.root / '.jarvis-grafos', root / 'graphify.exe')
            env = run.call_args.kwargs['env']
            self.assertNotIn('EXAMPLE_API_KEY', env)
            self.assertNotIn('EXAMPLE_SECRET', env)
            self.assertNotIn('EXAMPLE_PASSWORD', env)
            self.assertNotIn('EXAMPLE_ACCESS_KEY_ID', env)
            self.assertEqual(env['OLLAMA_BASE_URL'], 'http://127.0.0.1:11434/v1')

    def test_proxy_without_loopback_exemption_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); store = MemoryStore(root / 'vault')
            store.remember('Projeto fictício', project='alpha')
            with patch.dict(os.environ, {'HTTPS_PROXY': 'http://example.invalid:8080'}, clear=True):
                with patch('jarvis.graph_memory.subprocess.run') as run:
                    with self.assertRaisesRegex(ValueError, 'proxy'):
                        update_graph(store, 'alpha', store.root / '.jarvis-grafos', root / 'graphify.exe')
                    run.assert_not_called()

    def test_extraction_reports_missing_ollama_client_without_leaking_stderr(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); store = MemoryStore(root / 'vault')
            store.remember('Projeto fictício', project='alpha')
            class Result:
                returncode = 1
                stderr = b"the 'openai' package is required for this backend but is not installed. PRIVATE-DATA"
            with patch('jarvis.graph_memory.subprocess.run', return_value=Result()):
                with self.assertRaisesRegex(RuntimeError, "importar.*openai") as error:
                    update_graph(store, 'alpha', store.root / '.jarvis-grafos', root / 'fake.exe')
            self.assertNotIn('PRIVATE-DATA', str(error.exception))

    def test_extraction_timeout_is_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); store = MemoryStore(root / 'vault')
            store.remember('Projeto fictício', project='alpha')
            with patch('jarvis.graph_memory.subprocess.run', side_effect=subprocess.TimeoutExpired('fake', 600)):
                with self.assertRaisesRegex(RuntimeError, 'tempo'):
                    update_graph(store, 'alpha', store.root / '.jarvis-grafos', root / 'fake.exe')

    def test_generated_graph_gets_marker_only_if_notes_did_not_change(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); store = MemoryStore(root / 'vault')
            ident = store.remember('Calendário fictício azul', project='alpha')
            graph = store.root / '.jarvis-grafos' / 'projeto-alpha' / 'graphify-out' / 'graph.json'
            note = next((store.notes / 'projeto-alpha').rglob(ident + '.md'))
            class Result: returncode = 0
            def fake_extract(*args, **kwargs):
                graph.write_text(json.dumps({'nodes': [], 'links': []}), encoding='utf-8')
                return Result()
            with patch('jarvis.graph_memory.subprocess.run', side_effect=fake_extract):
                update_graph(store, 'alpha', store.root / '.jarvis-grafos', root / 'fake.exe')
            marker = graph.parent / 'jarvis-source.sha256'
            self.assertTrue(marker.read_text(encoding='utf-8'))
            def edit_during_extract(*args, **kwargs):
                note.write_text(note.read_text(encoding='utf-8').replace('azul', 'amarelo'), encoding='utf-8')
                return Result()
            with patch('jarvis.graph_memory.subprocess.run', side_effect=edit_during_extract):
                update_graph(store, 'alpha', store.root / '.jarvis-grafos', root / 'fake.exe')
            self.assertEqual(marker.read_text(encoding='utf-8'), '')

    def test_graph_retrieval_is_scoped_and_invalidated_by_external_edit(self):
        from jarvis.graph_memory import graph_source_fingerprint
        with tempfile.TemporaryDirectory() as tmp:
            store = MemoryStore(Path(tmp) / 'vault')
            ident = store.remember('Calendário fictício azul', project='alpha')
            store.remember('Calendário fictício verde', project='beta')
            folder = store.root / '.jarvis-grafos' / 'projeto-alpha' / 'graphify-out'
            folder.mkdir(parents=True)
            (folder / 'graph.json').write_text(json.dumps({'nodes': [
                {'id': 'a', 'label': 'Sprint'}, {'id': 'b', 'label': 'Calendário'}],
                'links': [{'source': 'a', 'target': 'b'}]}), encoding='utf-8')
            (folder / 'jarvis-source.sha256').write_text(graph_source_fingerprint(store, 'alpha'), encoding='utf-8')
            result = scoped_context(store, 'sprint', project='alpha')
            self.assertIn('azul', result)
            self.assertNotIn('verde', result)
            self.assertIn('Graphify', result)
            note = next((store.notes / 'projeto-alpha').rglob(ident + '.md'))
            note.write_text(note.read_text(encoding='utf-8').replace('azul', 'amarelo'), encoding='utf-8')
            self.assertEqual(scoped_context(store, 'sprint', project='alpha'), '')

    def test_write_waits_for_extraction_then_invalidates_old_graph(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); store = MemoryStore(root / 'vault')
            store.remember('Projeto azul', project='alpha')
            started, finish = Event(), Event()
            graph = store.root / '.jarvis-grafos' / 'projeto-alpha' / 'graphify-out' / 'graph.json'
            def fake_extract(*args, **kwargs):
                started.set()
                self.assertTrue(finish.wait(10))
                graph.parent.mkdir(parents=True, exist_ok=True)
                graph.write_text('{}', encoding='utf-8')
                class Result: returncode = 0
                return Result()
            with patch('jarvis.graph_memory.subprocess.run', side_effect=fake_extract):
                with ThreadPoolExecutor(max_workers=2) as pool:
                    extracting = pool.submit(update_graph, store, 'alpha', store.root / '.jarvis-grafos', root / 'graphify.exe')
                    self.assertTrue(started.wait(10))
                    writing = pool.submit(store.remember, 'Projeto amarelo', project='alpha')
                    try:
                        with self.assertRaises(TimeoutError): writing.result(timeout=.2)
                    finally:
                        finish.set()
                    extracting.result(timeout=10)
                    writing.result(timeout=10)
            self.assertFalse(graph.exists())

    def test_graph_uses_only_requested_project_and_local_endpoint(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); store = MemoryStore(root / 'vault')
            store.remember('Projeto azul', project='alpha')
            store.remember('Projeto verde', project='beta')
            class Result: returncode = 0
            with patch('jarvis.graph_memory.subprocess.run', return_value=Result()) as run:
                update_graph(store, 'alpha', root / 'graphs', root / 'graphify.exe')
            args, kwargs = run.call_args
            self.assertIn('projeto-alpha', str(args[0]))
            self.assertNotIn('projeto-beta', str(args[0]))
            self.assertEqual(kwargs['env']['OLLAMA_BASE_URL'], 'http://127.0.0.1:11434/v1')

    def test_graph_rejects_secret_in_manually_added_note(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); store = MemoryStore(root / 'vault')
            store.remember('Projeto azul', project='alpha')
            (store.notes / 'projeto-alpha' / 'pessoal' / 'extra.md').write_text('senha=123456', encoding='utf8')
            with self.assertRaises(ValueError): update_graph(store, 'alpha', root / 'graphs', root / 'graphify.exe')
