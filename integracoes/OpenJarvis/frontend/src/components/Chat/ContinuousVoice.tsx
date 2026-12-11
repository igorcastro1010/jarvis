import { useEffect, useState } from 'react';
import { authHeaders, getBase } from '../../lib/api';

type VoiceState = 'waiting' | 'listening' | 'processing' | 'speaking' | 'muted' | 'error';
type VoiceStatus = { state: VoiceState; error: string | null };

const labels: Record<VoiceState, string> = {
  waiting: 'Aguardando “Jarvis”',
  listening: 'Escutando',
  processing: 'Processando',
  speaking: 'Respondendo',
  muted: 'Microfone silenciado',
  error: 'Voz contínua indisponível',
};

export function ContinuousVoiceView({ status, busy, onToggle }: {
  status: VoiceStatus; busy: boolean; onToggle: () => void;
}) {
  return <div className="flex items-center gap-2 text-xs">
    <span role="status" aria-live="polite">Voz contínua: {labels[status.state]}</span>
    <button type="button" onClick={onToggle} disabled={busy}
      className="rounded border px-2 py-1 disabled:opacity-40">
      {status.state === 'error' ? 'Tentar novamente' : status.state === 'muted' ? 'Reativar microfone' : 'Silenciar microfone'}
    </button>
  </div>;
}

export function ContinuousVoice() {
  const [status, setStatus] = useState<VoiceStatus | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    let active = true;
    const poll = async () => {
      try {
        const response = await fetch(`${getBase()}/v1/speech/continuous`, { headers: authHeaders(), cache: 'no-store' });
        if (!response.ok) throw new Error('indisponível');
        const result = await response.json() as VoiceStatus;
        if (active) setStatus(result);
      } catch {
        if (active) setStatus(null);
      }
    };
    void poll();
    const timer = setInterval(poll, 2000);
    return () => { active = false; clearInterval(timer); };
  }, []);

  const toggle = async () => {
    if (!status || busy) return;
    setBusy(true);
    try {
      const action = status.state === 'muted' || status.state === 'error' ? 'unmute' : 'mute';
      const response = await fetch(`${getBase()}/v1/speech/continuous/${action}`, {
        method: 'POST', headers: authHeaders({ 'X-OpenJarvis-Voice-Control': '1' }),
      });
      if (!response.ok) throw new Error('indisponível');
      setStatus(await response.json() as VoiceStatus);
    } catch {
      setStatus({ state: 'error', error: 'Não foi possível alterar o microfone.' });
    } finally {
      setBusy(false);
    }
  };

  if (!status) return null;
  return <ContinuousVoiceView status={status} busy={busy} onToggle={() => void toggle()} />;
}
