import { beforeEach, describe, expect, it, vi } from 'vitest';

class MemoryStorage {
  private store = new Map<string, string>();
  getItem(key: string) { return this.store.get(key) ?? null; }
  setItem(key: string, value: string) { this.store.set(key, String(value)); }
  removeItem(key: string) { this.store.delete(key); }
}

beforeEach(() => {
  vi.resetModules();
  (globalThis as unknown as { localStorage: MemoryStorage }).localStorage = new MemoryStorage();
});

describe('project-bound conversations', () => {
  it('persists each scope and never carries another conversation history', async () => {
    const store = (await import('./store')).useAppStore;
    const first = store.getState().createConversation('test-model', 'alfa');
    store.getState().addMessage(first, { id: '1', role: 'user', content: 'alfa privado', timestamp: 1 });
    const second = store.getState().createConversation('test-model', 'beta');
    expect(store.getState().messages).toEqual([]);
    expect(store.getState().conversations.find((item) => item.id === second)?.jarvisProject).toBe('beta');
    store.getState().selectConversation(first);
    expect(store.getState().messages[0].content).toBe('alfa privado');
    expect(store.getState().conversations.find((item) => item.id === first)?.jarvisProject).toBe('alfa');
    vi.resetModules();
    const restored = (await import('./store')).useAppStore;
    expect(restored.getState().conversations.find((item) => item.id === first)?.jarvisProject).toBe('alfa');
  });
});
