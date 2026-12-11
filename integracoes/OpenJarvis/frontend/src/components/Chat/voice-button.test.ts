import { describe, expect, it } from 'vitest';
import { voiceButtonReason } from './voice-button';

describe('disponibilidade da conversa por voz', () => {
  it('permite iniciar quando o servidor e o modelo estão disponíveis', () => {
    expect(voiceButtonReason(true, false, 'modelo-local')).toBe('');
  });
  it('explica quando o servidor de voz ou o modelo estão indisponíveis', () => {
    expect(voiceButtonReason(false, false, 'modelo-local')).toContain('servidor');
    expect(voiceButtonReason(true, false, '')).toContain('modelo');
    expect(voiceButtonReason(true, true, 'modelo-local')).toContain('resposta');
  });
});
