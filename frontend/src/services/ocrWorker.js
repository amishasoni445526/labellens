import { createWorker } from 'tesseract.js';

const FOOD_KEYWORDS = [
  'nutrition',
  'ingredients',
  'serving',
  'energy',
  'kcal',
  'protein',
  'sugar',
  'sugars',
  'saturated',
  'fat',
  'sodium',
  'salt',
  'fiber',
  'fibre',
  'allergen',
  'contains',
];

function scoreOcrCandidate(rawText, confidence) {
  const lower = (rawText || '').toLowerCase();
  let keywordHits = 0;
  for (const kw of FOOD_KEYWORDS) {
    if (lower.includes(kw)) keywordHits += 1;
  }
  return {
    keywordHits,
    // Combine OCR confidence with recognized food-label keyword hits
    rankScore: confidence + keywordHits * 4,
  };
}

/**
 * Run OCR completely inside the user's browser via Tesseract.js Web Worker.
 * Automatically tries inverted high-pass preprocessing when standard polarity
 * struggles (e.g. white text on blue/dark glossy snack packaging).
 */
export async function extractLabelText(ocrDataUrl, onProgress, ocrInvertedUrl = '') {
  let passIndex = 0;
  const worker = await createWorker('eng', 1, {
    logger: (m) => {
      if (m.status === 'recognizing text' && typeof onProgress === 'function') {
        const base = passIndex === 0 ? 0 : 50;
        const span = ocrInvertedUrl ? 50 : 100;
        onProgress(Math.min(99, Math.round(base + (m.progress || 0) * span)));
      }
    },
  });

  try {
    const stdResult = await worker.recognize(ocrDataUrl);
    const stdText = (stdResult?.data?.text || '').trim();
    const stdConf = Number(stdResult?.data?.confidence || 0);
    const stdScore = scoreOcrCandidate(stdText, stdConf);

    let best = {
      rawText: stdText,
      confidence: stdConf,
      keywordHits: stdScore.keywordHits,
      rankScore: stdScore.rankScore,
    };

    // If normal polarity looks noisy or misses food keywords, try inverted polarity
    if (ocrInvertedUrl && (stdConf < 68 || stdScore.keywordHits < 4)) {
      passIndex = 1;
      const invResult = await worker.recognize(ocrInvertedUrl);
      const invText = (invResult?.data?.text || '').trim();
      const invConf = Number(invResult?.data?.confidence || 0);
      const invScore = scoreOcrCandidate(invText, invConf);

      if (invScore.rankScore > best.rankScore) {
        best = {
          rawText: invText,
          confidence: invConf,
          keywordHits: invScore.keywordHits,
          rankScore: invScore.rankScore,
        };
      }
    }

    if (typeof onProgress === 'function') onProgress(100);

    const alphaNumCount = (best.rawText.match(/[a-z0-9]/gi) || []).length;
    // Flag as unreadable only if confidence is truly very low AND almost no label keywords/text were found
    const isLowConfidence =
      alphaNumCount < 20 || (best.confidence < 32 && best.keywordHits < 2);

    return {
      rawText: best.rawText,
      confidence: Math.round(best.confidence * 10) / 10,
      isLowConfidence,
    };
  } finally {
    await worker.terminate();
  }
}
