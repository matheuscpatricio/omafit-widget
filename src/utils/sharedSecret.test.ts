import { describe, expect, it } from 'vitest';
import { sharedSecretsMatch } from '../../supabase/functions/_shared/shared-secret';

describe('sharedSecretsMatch', () => {
  it('exige os dois lados e ignora espaços nas pontas', () => {
    expect(sharedSecretsMatch('segredo', 'segredo')).toBe(true);
    expect(sharedSecretsMatch(' segredo ', 'segredo')).toBe(true);
  });

  it('falha fechado quando o segredo não está configurado ou não confere', () => {
    expect(sharedSecretsMatch('', 'segredo')).toBe(false);
    expect(sharedSecretsMatch(undefined, undefined)).toBe(false);
    expect(sharedSecretsMatch('segredo', 'outro')).toBe(false);
    expect(sharedSecretsMatch('segredo', 'segredo2')).toBe(false);
  });
});
