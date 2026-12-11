"""Restrição adicional de motor local durante uma chamada de voz."""

from contextvars import ContextVar

local_voice_request = ContextVar('openjarvis_local_voice_request', default=False)


def require_local_voice_engine(engine):
    if not local_voice_request.get():
        return engine
    from openjarvis.security.guardrails import GuardrailsEngine
    from openjarvis.telemetry.instrumented_engine import InstrumentedEngine
    underlying = engine
    while isinstance(underlying, (GuardrailsEngine, InstrumentedEngine)):
        underlying = underlying._engine if isinstance(underlying, GuardrailsEngine) else underlying._inner
    if (getattr(underlying, 'engine_id', None) != 'ollama'
            or getattr(underlying, '_host', None) != 'http://127.0.0.1:11434'):
        raise ValueError('Voz contínua exige motor Ollama local')
    return engine
