/**
 * Return local calendar date YYYY-MM-DD (avoids UTC midnight shift e.g. 00:00–05:30 IST).
 */
export function localTodayIso(date = new Date()) {
  const y = date.getFullYear();
  const m = String(date.getMonth() + 1).padStart(2, '0');
  const d = String(date.getDate()).padStart(2, '0');
  return `${y}-${m}-${d}`;
}

export function computeLiveBmi(weightKg, heightCm) {
  const w = Number(weightKg);
  const h = Number(heightCm);
  if (!Number.isFinite(w) || !Number.isFinite(h) || w <= 0 || h <= 0) return null;
  const hm = h / 100;
  return Math.round((w / (hm * hm)) * 10) / 10;
}

function thresholdPts(value, step, maxPts) {
  if (value <= step) return 0;
  for (let p = 1; p < maxPts; p += 1) {
    if (value <= step * (p + 1)) return p;
  }
  return maxPts;
}

/**
 * Lightweight client-side preview mirroring backend Nutri-Score 2023 rules while editing.
 */
export function computeDraftScore(nutrition = {}, servingSize = '100g', category = 'general') {
  const parse = (v) => {
    if (v === '' || v === null || v === undefined) return null;
    const n = Number(v);
    return Number.isFinite(n) && n >= 0 ? n : null;
  };
  let factor = 1;
  if (nutrition.basis === 'per_serving') {
    const m = (servingSize || '').match(/(\d+(?:\.\d+)?)\s*(g|gm|grams|ml)\b/i);
    if (m && Number(m[1]) > 0) factor = 100 / Number(m[1]);
  }
  const ekj = parse(nutrition.energy_kj) != null
    ? parse(nutrition.energy_kj) * factor
    : parse(nutrition.energy_kcal) != null
      ? parse(nutrition.energy_kcal) * factor * 4.184
      : null;
  const sugars = parse(nutrition.sugars_g) != null ? parse(nutrition.sugars_g) * factor : null;
  const satFat = parse(nutrition.saturated_fat_g) != null ? parse(nutrition.saturated_fat_g) * factor : null;
  const transFat = parse(nutrition.trans_fat_g) != null ? parse(nutrition.trans_fat_g) * factor : null;
  const salt = parse(nutrition.salt_g) != null
    ? parse(nutrition.salt_g) * factor
    : parse(nutrition.sodium_mg) != null
      ? (parse(nutrition.sodium_mg) * factor * 2.5) / 1000
      : null;
  const fibre = parse(nutrition.fibre_g) != null ? parse(nutrition.fibre_g) * factor : null;
  const protein = parse(nutrition.protein_g) != null ? parse(nutrition.protein_g) * factor : null;

  if ([ekj, sugars, satFat, salt, fibre, protein].every((v) => v === null)) {
    return { grade: 'N/A', score: null };
  }

  if (category === 'beverage') {
    const cut = (val, arr) => arr.filter((c) => val > c).length;
    const ePts = cut(ekj || 0, [30, 90, 150, 210, 240, 270, 300, 330, 360, 390]);
    const sPts = cut(sugars || 0, [0.5, 2, 3.5, 5, 6, 7, 8, 9, 10, 11]);
    const n = ePts + sPts + thresholdPts(satFat || 0, 1, 10) + thresholdPts(salt || 0, 0.2, 20) + ((transFat || 0) > 0.5 ? 2 : 0);
    const fPts = (fibre || 0) <= 3 ? 0 : Math.min(5, Math.ceil(((fibre || 0) - 3) / 1.1));
    const pPts = cut(protein || 0, [1.2, 1.5, 1.8, 2.1, 2.4, 2.7, 3.0]);
    const ns = n - (fPts + pPts);
    const score = Math.max(0, Math.min(100, Math.round(((52 - ns) / 64) * 100)));
    if ((ekj || 0) <= 5 && (sugars || 0) <= 0.1 && (salt || 0) <= 0.05) return { grade: 'A', score: Math.max(score, 95) };
    const grade = ns <= 2 ? 'B' : ns <= 6 ? 'C' : ns <= 9 ? 'D' : 'E';
    return { grade, score };
  }

  const n =
    thresholdPts(ekj || 0, 335, 10) +
    thresholdPts(sugars || 0, 3.4, 15) +
    thresholdPts(satFat || 0, 1, 10) +
    thresholdPts(salt || 0, 0.2, 20) +
    ((transFat || 0) > 0.5 ? 2 : 0);
  const fPts = (fibre || 0) <= 3 ? 0 : Math.min(5, Math.ceil(((fibre || 0) - 3) / 1.1));
  const pPts = n >= 11 ? 0 : thresholdPts(protein || 0, 2.4, 7);
  const ns = n - (fPts + pPts);
  const score = Math.max(0, Math.min(100, Math.round(((57 - ns) / 69) * 100)));
  const grade = score >= 80 ? 'A' : score >= 65 ? 'B' : score >= 50 ? 'C' : score >= 35 ? 'D' : 'E';
  return { grade, score };
}
