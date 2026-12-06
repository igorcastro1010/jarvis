"""Memória vinculada ao cofre Obsidian já conectado pelo OpenJarvis."""
from pathlib import Path

from .memory import MemoryStore, linked


class ConnectedObsidianMemory:
    """Resolve o conector a cada operação, sem selecionar ou conectar cofres."""

    @staticmethod
    def _store():
        from openjarvis.connectors.obsidian import ObsidianConnector
        from openjarvis.server.connectors_router import _instances

        connector = _instances.get('obsidian')
        if type(connector) is not ObsidianConnector or not connector.is_connected():
            raise ValueError('Cofre Obsidian conectado indisponível')
        root = Path(connector._vault_path).absolute()
        if any(linked(path) for path in (root, *root.parents)):
            raise ValueError('Links não são permitidos no caminho do cofre')
        return MemoryStore(root)

    def search(self, query, project=None, limit=4):
        return self._store().search(query, project=project, limit=limit)

    def graph_terms(self, query, project=None):
        return self._store().graph_terms(query, project=project)

    def remember(self, content, project=None, category='pessoal', origin='usuario'):
        return self._store().remember(content, project=project, category=category, origin=origin)

    def correct(self, ident, content, project=None):
        return self._store().correct(ident, content, project=project)
