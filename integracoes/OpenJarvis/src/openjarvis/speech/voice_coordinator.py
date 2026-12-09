"""Coordenação de turnos de voz com adaptadores injetáveis do OpenJarvis."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from threading import RLock
from time import monotonic

from .wake_session import WakeSession


class VoiceCoordinator:
    """Não abre microfone: consome transcrições e coordena áudio cancelável."""

    def __init__(self, respond, play, *, clock=monotonic, timeout_seconds=60, max_turns=4):
        if max_turns < 1:
            raise ValueError('max_turns deve ser positivo')
        self._respond, self._play, self._clock = respond, play, clock
        self._session = WakeSession(timeout_seconds)
        self._max_turns = max_turns
        self._lock = RLock()
        self._history = []
        self._audio = None
        self._worker = ThreadPoolExecutor(max_workers=1, thread_name_prefix='openjarvis-voice')
        self._future = None
        self._closed = False
        self.error = None

    @property
    def state(self):
        with self._lock:
            return self._session.state

    def accept_text(self, text, now=None):
        now = self._clock() if now is None else now
        with self._lock:
            if self._closed:
                return 'ignore'
            if self._session.expire(now):
                self._history.clear()
            action, content, ticket = self._session.heard(text, now)
            if action == 'interrupt':
                if self._audio is not None:
                    self._audio.stop()
            elif action == 'end':
                self._history.clear()
            elif action == 'answer':
                self.error = None
                self._future = self._worker.submit(self._answer, content, ticket, list(self._history))
            return action

    def _answer(self, text, ticket, history):
        audio = None
        try:
            response = self._respond(text, history)
            with self._lock:
                if self._closed or not self._session.speaking(ticket):
                    return
                audio = self._play(response)
                self._audio = audio
            audio.wait()
            with self._lock:
                if self._session.finished(ticket, self._clock()):
                    self._history.extend([{'role': 'user', 'content': text},
                                          {'role': 'assistant', 'content': response}])
                    self._history = self._history[-2 * self._max_turns:]
        except Exception:
            with self._lock:
                if self._session.finished(ticket, self._clock()):
                    self.error = 'Falha no processamento ou reprodução de voz.'
        finally:
            with self._lock:
                if self._audio is audio:
                    self._audio = None

    def mute(self):
        with self._lock:
            self._session.mute()
            self._history.clear()
            if self._audio is not None:
                self._audio.stop()

    def unmute(self):
        with self._lock:
            if not self._closed:
                self.error = None
                self._session.unmute()

    def expire(self, now=None):
        with self._lock:
            expired = self._session.expire(self._clock() if now is None else now)
            if expired:
                self._history.clear()
            return expired

    def wait(self, timeout=None):
        with self._lock:
            future = self._future
        if future is not None:
            future.result(timeout=timeout)

    def close(self):
        with self._lock:
            if self._closed:
                return
            self.mute()
            self._closed = True
        self._worker.shutdown(wait=False, cancel_futures=True)
