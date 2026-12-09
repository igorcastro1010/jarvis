import tempfile
import subprocess
import sys
import unittest
from pathlib import Path

from jarvis.memory import MemoryStore
from jarvis.openjarvis_memory import scoped_context, conversation_query


class ScopedContextTests(unittest.TestCase):
    def test_followup_uses_previous_user_question_not_assistant_text(self):
        from types import SimpleNamespace as Message
        messages = [Message(role='user', content='Como está o calendário Aurora?'),
                    Message(role='assistant', content='Projeto secreto inventado'),
                    Message(role='user', content='E a cor dele?')]
        query = conversation_query(messages)
        self.assertIn('calendário Aurora', query)
        self.assertIn('cor dele', query)
        self.assertNotIn('secreto', query)

    def test_new_subject_does_not_include_previous_question(self):
        from types import SimpleNamespace as Message
        messages = [Message(role='user', content='calendário Aurora'),
                    Message(role='user', content='Qual o horário da reunião?')]
        self.assertEqual(conversation_query(messages), messages[-1].content)

    def test_followup_recovers_only_the_selected_project(self):
        from types import SimpleNamespace as Message
        with tempfile.TemporaryDirectory() as directory:
            store = MemoryStore(Path(directory))
            store.remember('Calendário Aurora é azul', project='alfa')
            store.remember('Calendário Aurora é verde', project='beta')
            messages = [Message(role='user', content='Fale do calendário Aurora'),
                        Message(role='assistant', content='Claro'),
                        Message(role='user', content='E a cor dele?')]
            context = scoped_context(store, conversation_query(messages), project='alfa')
            self.assertIn('azul', context)
            self.assertNotIn('verde', context)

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
