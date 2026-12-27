import { describe, expect, it } from 'vitest';
import { computeBlobSha256 } from './tryonImagePrep';

describe('computeBlobSha256', () => {
  it('returns deterministic lowercase 64-char sha256 hex for identical blobs', async () => {
    const a = new Blob(['omafit-shopper-photo-bytes'], { type: 'image/jpeg' });
    const b = new Blob(['omafit-shopper-photo-bytes'], { type: 'image/jpeg' });
    const c = new Blob(['different-photo-bytes'], { type: 'image/jpeg' });

    const hashA = await computeBlobSha256(a);
    const hashB = await computeBlobSha256(b);
    const hashC = await computeBlobSha256(c);

    expect(hashA).toMatch(/^[a-f0-9]{64}$/);
    expect(hashA).toBe(hashB);
    expect(hashA).not.toBe(hashC);
  });
});
