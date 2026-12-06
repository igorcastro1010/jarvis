"""Comandos explícitos do usuário, sem delegar gravação ao modelo."""
import re

_CATEGORIES = {'pessoal': 'pessoal', 'preferência': 'preferencias', 'projeto': 'projetos',
               'decisão': 'decisoes', 'tarefa': 'tarefas', 'histórico': 'historico'}


def execute_memory_command(store, message, *, project):
    text = message.strip()
    match = re.fullmatch(r'(?:lembre|registre)\s+(pessoal|preferência|projeto|decisão|tarefa|histórico):\s*(.+)', text, re.I | re.S)
    if match:
        ident = store.remember(match.group(2), project=project,
                               category=_CATEGORIES[match.group(1).casefold()], origin='usuario')
        return f'Memória {ident} registrada neste contexto.'
    match = re.fullmatch(r'corrija memória\s+([0-9a-f]{12})\s+para\s+(.+)', text, re.I | re.S)
    if match:
        store.correct(match.group(1).lower(), match.group(2), project=project)
        return 'Memória corrigida neste contexto.'
    match = re.fullmatch(r'busque memória:\s*(.+)', text, re.I | re.S)
    if match:
        entries = store.search(match.group(1), project=project, limit=4)
        return '\n'.join(f"{e['id']}: {e['content'][:300]}" for e in entries) or 'Nenhuma memória encontrada neste contexto.'
    if re.match(r'^(?:lembre|registre|corrija memória|busque memória)\b', text, re.I):
        raise ValueError('Comando de memória inválido')
    return None
