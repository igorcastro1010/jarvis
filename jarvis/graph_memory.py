"""Extração Graphify sob demanda para um único escopo e Ollama local."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
from .memory import SECRET, default_store, linked, scope_name, tokens
from .network_policy import loopback_proxy_safe


def graph_source_fingerprint(store, project):
    """Impressão local de notas do escopo para detectar edições externas."""
    source = store.notes / scope_name(project)
    if linked(store.notes) or linked(source) or not source.is_dir():
        raise ValueError('Memórias do escopo indisponíveis')
    paths = sorted(source.rglob('*.md'))
    if len(paths) > 500:
        raise ValueError('Notas demais para validar o grafo')
    digest = hashlib.sha256()
    for path in paths:
        ancestors = (path, *[p for p in path.parents if p != source and source in p.parents])
        if any(linked(p) for p in ancestors) or path.stat().st_nlink != 1 or path.stat().st_size > 200_000:
            raise ValueError('Nota inválida para validação do grafo')
        digest.update(str(path.relative_to(source)).encode('utf-8'))
        digest.update(b'\0')
        digest.update(hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def related_terms(store, query, project):
    """Retorne rótulos vizinhos; nunca retorne conteúdo do grafo ao modelo."""
    scope = scope_name(project)
    graphs = store.root / '.jarvis-grafos'
    folder = graphs / scope / 'graphify-out'
    path, marker = folder / 'graph.json', folder / 'jarvis-source.sha256'
    try:
        with store.operation_lock():
            if any(linked(p) for p in (graphs, graphs / scope, folder, path, marker)):
                return []
            if (not path.is_file() or not marker.is_file() or path.stat().st_size > 2_000_000
                    or marker.stat().st_size > 128 or path.stat().st_nlink != 1 or marker.stat().st_nlink != 1):
                return []
            if marker.read_text(encoding='utf-8').strip() != graph_source_fingerprint(store, project):
                return []
            graph = json.loads(path.read_text(encoding='utf-8'))
        nodes = graph.get('nodes', [])
        edges = graph.get('links', graph.get('edges', []))
        if not isinstance(nodes, list) or not isinstance(edges, list): return []
        labels = {str(n['id']): n['label'] for n in nodes[:500]
                  if isinstance(n, dict) and isinstance(n.get('id'), str) and isinstance(n.get('label'), str)}
        matched = {key for key, label in labels.items() if tokens(label) & tokens(query)}
        result = []
        for edge in edges[:1000]:
            if not isinstance(edge, dict): continue
            a, b = edge.get('source'), edge.get('target')
            for first, second in ((a, b), (b, a)):
                if isinstance(first, str) and isinstance(second, str) and first in matched and second in labels:
                    words = tokens(labels[second])
                    if words: result.append(' '.join(sorted(words))[:100])
                    if len(result) == 3: return result
        return result
    except (OSError, ValueError, TypeError, json.JSONDecodeError):
        return []


def update_graph(store, project, output_root, executable):
    with store.operation_lock():
        return _update_graph(store, project, output_root, executable)


def _update_graph(store, project, output_root, executable):
    scope = scope_name(project)
    source = store.notes / scope
    if not source.is_dir() or linked(store.notes) or linked(source): raise ValueError('Não há memórias nesse contexto.')
    for path in source.rglob('*'):
        if linked(path) or (path.is_file() and path.stat().st_nlink != 1):
            raise ValueError('Links não são permitidos na extração.')
        if path.is_file() and path.suffix.lower() == '.md' and SECRET.search(path.read_text(encoding='utf8')):
            raise ValueError('Possível credencial encontrada. Remova-a antes de gerar o grafo.')
    output_root = Path(output_root).absolute()
    output = output_root / scope
    if any(linked(p) for p in (output, output_root, *output_root.parents)):
        raise ValueError('Grafo contém links')
    output.mkdir(parents=True, exist_ok=True)
    graph_folder = output / 'graphify-out'
    if linked(graph_folder): raise ValueError('Grafo contém links')
    graph_folder.mkdir(parents=True, exist_ok=True)
    for existing in graph_folder.rglob('*'):
        if linked(existing) or (existing.is_file() and existing.stat().st_nlink != 1):
            raise ValueError('Grafo contém links')
    marker = graph_folder / 'jarvis-source.sha256'
    if any(linked(p) for p in (output_root, output, graph_folder, marker)):
        raise ValueError('Grafo contém links')
    if marker.exists() and marker.stat().st_nlink != 1: raise ValueError('Marcador inválido')
    marker.write_text('', encoding='utf-8')
    original_fingerprint = graph_source_fingerprint(store, project)
    env = os.environ.copy()
    if not loopback_proxy_safe(env):
        raise ValueError('O proxy não possui exceção para Ollama local; extração bloqueada.')
    for key in list(env):
        if any(term in key.upper() for term in ('API_KEY', 'ACCESS_KEY', 'PRIVATE_KEY', 'TOKEN', 'SECRET', 'PASSWORD', 'CREDENTIAL')):
            env.pop(key, None)
    env['OLLAMA_BASE_URL'] = 'http://127.0.0.1:11434/v1'
    env['OLLAMA_HOST'] = '127.0.0.1:11434'
    env['OLLAMA_API_KEY'] = 'local'
    cmd = [str(executable), 'extract', str(source), '--backend', 'ollama', '--model', 'qwen2.5:3b',
           '--max-concurrency', '1', '--api-timeout', '120', '--no-cluster', '--out', str(output)]
    try:
        result = subprocess.run(cmd, env=env, capture_output=True, timeout=600, check=False)
    except subprocess.TimeoutExpired:
        raise RuntimeError('Graphify excedeu o tempo de extração.') from None
    if result.returncode:
        stderr = result.stderr or b''
        if b"'openai' package is required" in stderr.lower():
            raise RuntimeError("Graphify não conseguiu importar o cliente Python 'openai' no próprio ambiente.")
        raise RuntimeError('Graphify falhou; verifique instalação e Ollama local.')
    graph = graph_folder / 'graph.json'
    if (graph.is_file() and not linked(graph) and graph.stat().st_nlink == 1
            and graph_source_fingerprint(store, project) == original_fingerprint):
        marker.write_text(original_fingerprint, encoding='utf-8')
    return graph


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--projeto', default=None, help='Nome exato; omita para memórias pessoais')
    args = parser.parse_args()
    root = Path(__file__).resolve().parent.parent
    executable = root / 'data/graphify-venv/Scripts/graphify.exe'
    store = default_store()
    path = update_graph(store, args.projeto, store.root / '.jarvis-grafos', executable)
    print('Grafo gerado em:', path)


if __name__ == '__main__': main()
