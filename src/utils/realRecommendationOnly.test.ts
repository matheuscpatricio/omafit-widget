import { describe, expect, it } from 'vitest';
import { readFileSync } from 'node:fs';

const src = readFileSync(new URL('../components/TryOnWidget.tsx', import.meta.url), 'utf8');

function between(start: string, end: string): string {
  const a = src.indexOf(start);
  expect(a).toBeGreaterThan(-1);
  const b = src.indexOf(end, a + start.length);
  return src.slice(a, b > -1 ? b : undefined);
}

describe('provisional/default size never counts as a cart recommendation (hosted widget)', () => {
  it('main add-to-cart uses only the real recommender size', () => {
    const handler = between('const handleAddToCart = (shopperSize?: string)', 'const pushVariantToBundle');
    expect(handler).toContain("recommendationMode: (realCartRecommendationSizeRef.current ? 'single' : null)");
    expect(handler).not.toContain('calculatedSize || recommendedSize ? \'single\'');
  });

  it('suggested-product cards use only the real recommender size', () => {
    const handler = between('const handleSuggestedProductAddToCart = async', 'const callGPTAssistant');
    expect(handler).toContain('realCartRecommendationSizeRef.current');
    expect(handler).not.toContain('calculatedSize || recommendedSize');
  });

  it('the "M" fallbacks are never recorded as a real recommendation', () => {
    // form-only: records only when the calculator returned a size
    expect(src).toContain('realCartRecommendationSizeRef.current = sizeResult?.size ? String(sizeResult.size).trim() || null : null;');
    // provisional: records only the calculator result, never provisionalSize (which may be "M")
    const prov = between('const provisionalCalculatedSize =', 'const uploadedModelImageUrl');
    expect(prov).toContain("'M'");
    expect(prov).toContain('provisionalCalculatedSize =\n      sizeChart.length > 0 ? calculateRecommendedSize(measurementsForProvisionalCalc as any, sizeChart)?.size : null;');
    expect(prov).toContain('realCartRecommendationSizeRef.current = provisionalCalculatedSize');
    expect(prov).not.toMatch(/realCartRecommendationSizeRef\.current =[^;]*provisionalSize/);
    // user_input echo can be the provisional "M"; it must not be recorded
    const userInput = between('if (isUserInput && userRecommendedSize) {', '} else if (bm && sizeChart.length > 0');
    expect(userInput).not.toContain('realCartRecommendationSizeRef');
  });

  it('stored try-on cart lines are only kept for a real recommendation', () => {
    expect(src).toContain("const algoSize = String(realCartRecommendationSizeRef.current || '').trim();");
    expect(src).toContain('if (jobCtx && algoSize) {');
  });

  it('reset clears the real recommendation', () => {
    expect(src).toContain('realCartRecommendationSizeRef.current = null;');
  });
});
