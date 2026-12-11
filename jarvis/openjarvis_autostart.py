"""Inicialização discreta do servidor OpenJarvis já instalado no Windows."""

import argparse
import importlib.util
import os
from pathlib import Path
import re
import socket
import subprocess
import sys


def port_in_use(port):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.5)
        return sock.connect_ex(('127.0.0.1', port)) == 0


def launch(home, model, port, *, spawn=subprocess.Popen):
    home = Path(home).resolve()
    executable = home / '.venv' / 'Scripts' / 'jarvis.exe'
    if not executable.is_file():
        raise RuntimeError('Executável do OpenJarvis instalado não encontrado')
    if Path(sys.executable).resolve().parent != executable.parent.resolve():
        raise RuntimeError('O iniciador exige o Python do próprio OpenJarvis')
    try:
        voice_installed = importlib.util.find_spec('openjarvis.server.continuous_voice') is not None
    except (ImportError, ModuleNotFoundError, ValueError):
        voice_installed = False
    if not voice_installed:
        raise RuntimeError('A extensão de voz contínua ainda não está instalada')
    if (not re.fullmatch(r'[A-Za-z0-9._-]+(?::[A-Za-z0-9._-]+)?', model)
            or model.casefold().endswith(':cloud') or not 1 <= port <= 65535):
        raise ValueError('Modelo ou porta inválida')
    if port_in_use(port):
        return False
    environment = os.environ.copy()
    environment['OPENJARVIS_CONTINUOUS_VOICE'] = '1'
    command = [str(executable), 'serve', '--host', '127.0.0.1', '--port', str(port),
               '--engine', 'ollama', '--model', model, '--agent', 'orchestrator']
    spawn(command, cwd=str(home), env=environment,
          creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0), close_fds=True)
    return True


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--home', required=True)
    parser.add_argument('--model', required=True)
    parser.add_argument('--port', type=int, default=8765)
    args = parser.parse_args()
    launch(args.home, args.model, args.port)


if __name__ == '__main__':
    main()
