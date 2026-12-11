"""Estado de uma sessão de voz local; não captura áudio nem executa ações."""

from __future__ import annotations

import re
from threading import RLock

_WAKE = re.compile(r'\bj[ae]rvis\b', re.IGNORECASE)
_END = {'encerrar conversa', 'terminar conversa', 'finalizar conversa'}
_STOP = {'pare', 'parar', 'silêncio', 'silencio', 'interromper'}


class WakeSession:
    """Coordena conversas; números de geração invalidam respostas canceladas."""

    def __init__(self, timeout_seconds: float = 60):
        if timeout_seconds <= 0:
            raise ValueError('timeout_seconds deve ser positivo')
        self.timeout_seconds = timeout_seconds
        self.state = 'waiting'
        self._generation = 0
        self._last_activity = 0.0
        self._lock = RLock()

    def heard(self, text: str, now: float) -> tuple[str, str, int | None]:
        with self._lock:
            if self.state == 'muted':
                return 'ignore', '', None
            self.expire(now)
            text = text.strip()
            match = _WAKE.search(text)
            if self.state in ('processing', 'speaking'):
                command = text[match.end():].strip(' ,.!?:;-').casefold() if match else ''
                if command not in _STOP:
                    return 'ignore', '', None
                self._generation += 1
                self.state = 'listening'
                self._last_activity = now
                return 'interrupt', '', self._generation
            if self.state == 'waiting':
                if not match:
                    return 'ignore', '', None
                text = text[match.end():].strip(' ,.!?:;-')
                self.state = 'listening'
            normalized = text.casefold().strip(' .!?')
            self._last_activity = now
            if normalized in _END:
                self._generation += 1
                self.state = 'waiting'
                return 'end', '', None
            if not text:
                return 'ready', '', None
            self._generation += 1
            self.state = 'processing'
            return 'answer', text, self._generation

    def speaking(self, ticket: int) -> bool:
        with self._lock:
            if self.state != 'processing' or ticket != self._generation:
                return False
            self.state = 'speaking'
            return True

    def finished(self, ticket: int, now: float) -> bool:
        with self._lock:
            if self.state not in ('processing', 'speaking') or ticket != self._generation:
                return False
            self.state = 'listening'
            self._last_activity = now
            return True

    def expire(self, now: float) -> bool:
        with self._lock:
            if self.state != 'listening' or now - self._last_activity < self.timeout_seconds:
                return False
            self._generation += 1
            self.state = 'waiting'
            return True

    def mute(self) -> None:
        with self._lock:
            self._generation += 1
            self.state = 'muted'

    def unmute(self) -> None:
        with self._lock:
            if self.state == 'muted':
                self.state = 'waiting'
