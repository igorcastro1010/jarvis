"""Síntese Kokoro local e reprodução cancelável em stream próprio."""

from io import BytesIO
from threading import Event, Thread
import wave


def _output_stream(**kwargs):
    import sounddevice as sd
    return sd.RawOutputStream(**kwargs)


class _Playback:
    def __init__(self, backend, voice_id, speed, text, stream_factory):
        self._stop = Event()
        self._error = None
        self._thread = Thread(target=self._run, args=(backend, voice_id, speed, text, stream_factory),
                              daemon=True, name='openjarvis-playback')
        self._thread.start()

    def _run(self, backend, voice_id, speed, text, stream_factory):
        try:
            result = backend.synthesize(text, voice_id=voice_id, speed=speed, output_format='wav')
            if self._stop.is_set():
                return
            with wave.open(BytesIO(result.audio), 'rb') as audio:
                if audio.getsampwidth() != 2 or audio.getnchannels() not in (1, 2):
                    raise ValueError('Formato de áudio de resposta incompatível')
                rate = audio.getframerate()
                with stream_factory(samplerate=rate, channels=audio.getnchannels(), dtype='int16') as stream:
                    while not self._stop.is_set():
                        data = audio.readframes(max(1, rate // 20))
                        if not data:
                            break
                        stream.write(data)
        except Exception as exc:
            self._error = exc

    def stop(self):
        self._stop.set()

    def wait(self):
        self._thread.join()
        if self._error is not None:
            raise self._error


class LocalVoicePlayback:
    def __init__(self, backend, voice_id, *, speed=1.0, stream_factory=_output_stream):
        if getattr(backend, 'backend_id', None) != 'kokoro':
            raise ValueError('A voz contínua exige síntese Kokoro local')
        self._backend, self._voice_id, self._speed = backend, voice_id, speed
        self._stream_factory = stream_factory

    def __call__(self, text):
        if not text.strip() or len(text) > 5000:
            raise ValueError('Texto de síntese inválido')
        return _Playback(self._backend, self._voice_id, self._speed, text, self._stream_factory)
