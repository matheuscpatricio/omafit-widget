import { describe, expect, it } from 'vitest';
import {
  isAllowedCheckoutReturnUrl,
  isAllowedStripePriceId,
} from '../../supabase/functions/_shared/checkout-guard';

describe('checkout guard', () => {
  it('aceita retorno no site da Omafit e em localhost', () => {
    expect(isAllowedCheckoutReturnUrl('https://omafit.co/success?session_id={CHECKOUT_SESSION_ID}')).toBe(true);
    expect(isAllowedCheckoutReturnUrl('http://localhost:5173/pricing')).toBe(true);
  });

  it('recusa outro site', () => {
    expect(isAllowedCheckoutReturnUrl('https://evil.example/phish')).toBe(false);
    expect(isAllowedCheckoutReturnUrl('https://omafit.co.evil.example/success')).toBe(false);
    expect(isAllowedCheckoutReturnUrl('javascript:alert(1)')).toBe(false);
  });

  it('só aceita os preços conhecidos', () => {
    expect(isAllowedStripePriceId('price_1SL4RkHmxK0nVXtdMMKHgpCD')).toBe(true);
    expect(isAllowedStripePriceId('price_other')).toBe(false);
  });
});
