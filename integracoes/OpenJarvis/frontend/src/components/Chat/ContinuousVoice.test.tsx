import { renderToStaticMarkup } from 'react-dom/server';
import { describe, expect, it, vi } from 'vitest';
import { ContinuousVoiceView } from './ContinuousVoice';

describe('controles de voz contínua', () => {
  it.each([
    ['waiting', 'Aguardando', 'Silenciar microfone'],
    ['listening', 'Escutando', 'Silenciar microfone'],
    ['processing', 'Processando', 'Silenciar microfone'],
    ['speaking', 'Respondendo', 'Silenciar microfone'],
    ['muted', 'Microfone silenciado', 'Reativar microfone'],
    ['error', 'Voz contínua indisponível', 'Tentar novamente'],
  ] as const)('informa %s e oferece o controle correto', (state, label, button) => {
    const html = renderToStaticMarkup(<ContinuousVoiceView status={{ state, error: null }} busy={false} onToggle={vi.fn()} />);
    expect(html).toContain(label);
    expect(html).toContain(button);
    expect(html).toContain('role="status"');
    expect(html).toContain('aria-live="polite"');
  });

  it('desativa o botão enquanto processa o controle', () => {
    const html = renderToStaticMarkup(<ContinuousVoiceView status={{ state: 'waiting', error: null }} busy onToggle={vi.fn()} />);
    expect(html).toContain('disabled');
  });
});
