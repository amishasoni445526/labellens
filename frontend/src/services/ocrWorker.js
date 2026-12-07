import { createWorker } from 'tesseract.js';

/**
 * Run OCR completely inside the user's browser via Tesseract.js Web Worker.
 * Zero external API calls.
 */
export async function extractLabelText(ocrDataUrl, onProgress) {
  const worker = await createWorker('eng', 1, {
    logger: (m) => {
      if (m.status === 'recognizing text' && typeof onProgress === 'function') {
        onProgress(Math.round((m.progress || 0) * 100));
      }
    },
  });

  try {
    const result = await worker.recognize(ocrDataUrl);
    const rawText = (result?.data?.text || '').trim();
    const confidence = Number(result?.data?.confidence || 0);
    const isLowConfidence = confidence < 45 || rawText.length < 15;

    return {
      rawText,
      confidence: Math.round(confidence * 10) / 10,
      isLowConfidence,
    };
  } finally {
    await worker.terminate();
  }
}
