export function voiceButtonReason(available: boolean, streaming: boolean, model: string): string {
  if (!available) return 'Reconhecimento de voz indisponível no servidor.';
  if (streaming) return 'Aguarde a resposta atual terminar.';
  if (!model) return 'Selecione um modelo antes de conversar por voz.';
  return '';
}
