/** Mark caller-supplied history with the scope bound to its conversation. */
export function projectChatMessages(
  messages: Array<{ role: string; content: string }>,
  project?: string,
): Array<{ role: string; content: string; jarvis_project?: string }> {
  return messages.map((message) => project ? { ...message, jarvis_project: project } : { ...message });
}
