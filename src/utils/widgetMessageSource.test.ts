import { describe, expect, it } from 'vitest';
import { isTrustedWidgetParentMessage } from './widgetMessageSource';

describe('isTrustedWidgetParentMessage', () => {
  it('aceita a janela pai', () => {
    const parent = { name: 'parent' };
    expect(isTrustedWidgetParentMessage({ source: parent }, parent)).toBe(true);
  });

  it('recusa outra janela ou origem vazia', () => {
    const parent = { name: 'parent' };
    expect(isTrustedWidgetParentMessage({ source: { name: 'other' } }, parent)).toBe(false);
    expect(isTrustedWidgetParentMessage({ source: null }, parent)).toBe(false);
  });
});
