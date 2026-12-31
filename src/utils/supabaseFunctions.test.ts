import fs from 'node:fs';
import { describe, expect, it, vi, beforeEach, afterEach } from 'vitest';
import {
  buildTryonStatusUrl,
  getSupabaseFunctionUrl,
  getSupabaseProjectUrl,
  isHtmlLikeHttpBody,
  OMAFIT_SUPABASE_URL_FALLBACK,
} from './supabaseFunctions';

describe('supabaseFunctions', () => {
  const originalEnv = { ...import.meta.env };

  beforeEach(() => {
    vi.stubGlobal('import', { meta: { env: { ...originalEnv } } });
  });

  afterEach(() => {
    Object.assign(import.meta.env, originalEnv);
  });

  it('falls back to known project url when env is missing', () => {
    import.meta.env.VITE_SUPABASE_URL = '';
    expect(getSupabaseProjectUrl()).toBe(OMAFIT_SUPABASE_URL_FALLBACK);
  });

  it('builds function urls from project url', () => {
    import.meta.env.VITE_SUPABASE_URL = 'https://example.supabase.co/';
    expect(getSupabaseFunctionUrl('tryon')).toBe('https://example.supabase.co/functions/v1/tryon');
    expect(getSupabaseFunctionUrl('tryon-status', 'abc-123')).toBe(
      'https://example.supabase.co/functions/v1/tryon-status/abc-123',
    );
  });

  it('detects html error bodies', () => {
    expect(isHtmlLikeHttpBody('<!DOCTYPE html><html><title>Page not found')).toBe(true);
    expect(isHtmlLikeHttpBody('{"error":"x"}')).toBe(false);
  });
});

describe('tryon-status public_id', () => {
  it('adds the widget public_id as an encoded query parameter', () => {
    const url = new URL(buildTryonStatusUrl('pred/123', ' wgt_pub_test&x=1 '));
    expect(url.pathname).toBe('/functions/v1/tryon-status/pred%2F123');
    expect(url.searchParams.get('public_id')).toBe('wgt_pub_test&x=1');
  });

  it('omits public_id when it is missing or the default placeholder', () => {
    for (const value of [undefined, '', '   ', 'wgt_pub_default']) {
      const url = buildTryonStatusUrl('pred_123', value);
      expect(url).toBe(getSupabaseFunctionUrl('tryon-status', 'pred_123'));
    }
  });

  it('is used by every tryon-status poll in the widget', () => {
    const widget = fs.readFileSync(new URL('../components/TryOnWidget.tsx', import.meta.url), 'utf8');
    const generator = fs.readFileSync(new URL('../components/WidgetGeneratorPage.tsx', import.meta.url), 'utf8');
    expect(widget).toContain('buildTryonStatusUrl(predictionId, publicIdRef.current || publicId)');
    expect(widget).not.toContain("getSupabaseFunctionUrl('tryon-status', predictionId)");
    expect(generator).toContain('buildTryonStatusUrl(predictionId, publicId)');
    expect(generator).not.toContain('/functions/v1/tryon-status/');
  });
});
