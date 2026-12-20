const ALLOWED_RETURN_ORIGINS = new Set([
  'https://omafit.co',
  'https://www.omafit.co',
  'https://omafit.netlify.app',
  'http://localhost:5173',
  'http://127.0.0.1:5173',
]);

export const ALLOWED_STRIPE_PRICE_IDS = new Set([
  'price_1SL4RkHmxK0nVXtdMMKHgpCD',
  'price_1SL4RkHmxK0nVXtdgkZXUalu',
  'price_1SL4RkHmxK0nVXtdvywZ4buS',
  'price_1SL4RkHmxK0nVXtdaIluRwms',
]);

export function isAllowedCheckoutReturnUrl(value: string): boolean {
  try {
    const url = new URL(value);
    if (url.username || url.password) return false;
    if (url.protocol !== 'https:' && url.protocol !== 'http:') return false;
    return ALLOWED_RETURN_ORIGINS.has(url.origin);
  } catch {
    return false;
  }
}

export function isAllowedStripePriceId(value: string): boolean {
  return ALLOWED_STRIPE_PRICE_IDS.has(value);
}
