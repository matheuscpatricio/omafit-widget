/** Mensagens do embed só valem quando vêm da janela que embutiu o widget. */
export function isTrustedWidgetParentMessage(
  event: { source: unknown },
  parent: unknown = typeof window === 'undefined' ? null : window.parent,
): boolean {
  return event.source != null && event.source === parent;
}
