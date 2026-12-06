import { describe, expect, it } from 'vitest';
import { projectChatMessages } from './project-chat';

describe('project chat payload', () => {
  it('tags history with its immutable conversation scope', () => {
    const messages = [{ role: 'user', content: 'Olá' }, { role: 'assistant', content: 'Olá' }];
    expect(projectChatMessages(messages, 'alfa')).toEqual(messages.map((message) => ({ ...message, jarvis_project: 'alfa' })));
    expect(projectChatMessages(messages, undefined)).toEqual(messages);
  });
});
