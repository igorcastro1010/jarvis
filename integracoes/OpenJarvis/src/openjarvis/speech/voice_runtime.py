"""Integra captura local e coordenação, com dependências de áudio injetáveis."""

from threading import RLock

from .voice_capture import VoiceCapture
from .voice_coordinator import VoiceCoordinator


class VoiceRuntime:
    def __init__(self, backend, respond, play, *, stream_factory=None, segmenter_factory=None,
                 timeout_seconds=60, max_turns=4):
        self._lock = RLock()
        self._closed = False
        self._coordinator = VoiceCoordinator(respond, play, timeout_seconds=timeout_seconds,
                                             max_turns=max_turns)
        self._coordinator.mute()
        options = {}
        if stream_factory is not None:
            options['stream_factory'] = stream_factory
        if segmenter_factory is not None:
            options['segmenter_factory'] = segmenter_factory
        self._capture = VoiceCapture(backend, self._coordinator.accept_text,
                                     on_idle=self._coordinator.expire, **options)

    @property
    def state(self):
        return self._coordinator.state

    @property
    def error(self):
        return self._capture.error or self._coordinator.error

    @property
    def diagnostics(self):
        return self._capture.diagnostics

    def start(self):
        with self._lock:
            if self._closed:
                raise RuntimeError('Voz encerrada')
            self._coordinator.unmute()
            self._capture.start()

    def mute(self):
        with self._lock:
            self._capture.mute()
            self._coordinator.mute()

    def unmute(self):
        self.start()

    def close(self):
        with self._lock:
            if self._closed:
                return
            self._closed = True
            self._capture.close()
            self._coordinator.close()
