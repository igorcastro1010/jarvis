"""Captura local limitada e transcrição pelo backend de voz do OpenJarvis."""

from __future__ import annotations

from threading import Condition, Thread

from .voice_io import _frames_to_wav, _rms

_RATE = 16000
_CHUNK = 1024


class SpeechSegmenter:
    """Descarta silêncio/ruído curto e limita a duração de cada gravação."""

    def __init__(self, threshold=500, silence_chunks=16, min_speech_chunks=4, max_chunks=235):
        if threshold <= 0 or min(silence_chunks, min_speech_chunks, max_chunks) < 1 or max_chunks < min_speech_chunks:
            raise ValueError('Parâmetros de captura inválidos')
        self.threshold, self.silence_chunks = threshold, silence_chunks
        self.min_speech_chunks, self.max_chunks = min_speech_chunks, max_chunks
        self.last_loud = False
        self.reset()

    def reset(self):
        self.frames = []
        self.loud = 0
        self.quiet = 0

    def feed(self, data):
        if not data or len(data) % 2:
            raise ValueError('Bloco de áudio inválido')
        loud = _rms(data) >= self.threshold
        self.last_loud = loud
        if loud:
            self.loud += 1
            self.quiet = 0
        elif self.frames:
            self.quiet += 1
        else:
            return None
        self.frames.append(data)
        if self.quiet >= self.silence_chunks or len(self.frames) >= self.max_chunks:
            result = _frames_to_wav(self.frames, _RATE) if self.loud >= self.min_speech_chunks else None
            self.reset()
            return result
        return None


def _native_stream():
    import sounddevice as sd
    return sd.RawInputStream(samplerate=_RATE, channels=1, dtype='int16', blocksize=_CHUNK)


class VoiceCapture:
    """Escuta somente quando habilitada; fecha o dispositivo antes de transcrever."""

    def __init__(self, backend, on_text, *, on_idle=None, stream_factory=_native_stream,
                 segmenter_factory=SpeechSegmenter):
        self._backend, self._on_text, self._on_idle = backend, on_text, on_idle
        self._stream_factory, self._segmenter_factory = stream_factory, segmenter_factory
        self._condition = Condition()
        self._enabled = False
        self._closed = False
        self._epoch = 0
        self._thread = None
        self._segments = 0
        self._blocks = 0
        self._above_threshold = 0
        self._transcriptions = 0
        self._accepted = 0
        self.error = None

    @property
    def diagnostics(self):
        """Contadores em memória; não armazenam áudio nem transcrições."""
        with self._condition:
            return {'blocks': self._blocks, 'above_threshold': self._above_threshold, 'segments': self._segments, 'transcriptions': self._transcriptions,
                    'accepted': self._accepted}

    def start(self):
        with self._condition:
            if self._closed:
                raise RuntimeError('Captura encerrada')
            self.error = None
            if self._thread is None:
                self._thread = Thread(target=self._run, daemon=True, name='openjarvis-microphone')
                self._thread.start()
            self._enabled = True
            self._condition.notify_all()

    def mute(self):
        with self._condition:
            self._enabled = False
            self._epoch += 1
            self._condition.notify_all()

    def unmute(self):
        self.start()

    def close(self):
        with self._condition:
            self._enabled = False
            self._closed = True
            self._epoch += 1
            self._condition.notify_all()
            thread = self._thread
        if thread is not None:
            thread.join(timeout=1)

    def _valid(self, epoch):
        with self._condition:
            return self._enabled and not self._closed and self._epoch == epoch

    def _run(self):
        while True:
            with self._condition:
                self._condition.wait_for(lambda: self._enabled or self._closed)
                if self._closed:
                    return
                epoch = self._epoch
            try:
                segment = None
                detector = self._segmenter_factory()
                with self._stream_factory() as stream:
                    while self._valid(epoch) and segment is None:
                        data, _overflow = stream.read(_CHUNK)
                        if not self._valid(epoch):
                            break
                        segment = detector.feed(bytes(data))
                        with self._condition:
                            self._blocks += 1
                            if detector.last_loud:
                                self._above_threshold += 1
                        if self._on_idle is not None:
                            self._on_idle()
                if segment is None or not self._valid(epoch):
                    continue
                with self._condition:
                    if not self._valid(epoch):
                        continue
                    self._segments += 1
                result = self._backend.transcribe(segment, format='wav', language='pt')
                with self._condition:
                    if self._enabled and not self._closed and self._epoch == epoch:
                        self._transcriptions += 1
                        if result.text.strip() and self._on_text(result.text) in ('ready', 'answer'):
                            self._accepted += 1
            except Exception:
                with self._condition:
                    if self._epoch == epoch and not self._closed:
                        self.error = 'Falha na captura ou transcrição de voz.'
                        self._enabled = False
