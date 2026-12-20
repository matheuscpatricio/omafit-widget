/** Comparação em tempo constante. Segredo ausente nunca autentica. */
export function sharedSecretsMatch(
  expected: string | null | undefined,
  provided: string | null | undefined,
): boolean {
  const left = String(expected || '').trim();
  const right = String(provided || '').trim();
  if (!left || !right || left.length !== right.length) return false;
  let diff = 0;
  for (let i = 0; i < left.length; i++) {
    diff |= left.charCodeAt(i) ^ right.charCodeAt(i);
  }
  return diff === 0;
}
