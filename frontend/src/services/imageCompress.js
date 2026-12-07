const ALLOWED_TYPES = new Set(['image/jpeg', 'image/png', 'image/webp']);
const MAX_INPUT_BYTES = 15 * 1024 * 1024;

/**
 * Resize and compress a food label image client-side to <= 1600px JPEG
 * so uploads stay fast and comfortably under Vercel's 4.5 MB body limit.
 * Also returns a contrast-enhanced grayscale data URL for sharper OCR.
 */
export async function compressLabelImage(file, maxDim = 1600, quality = 0.82) {
  if (!file) {
    throw new Error('Please choose or capture an image first.');
  }
  if (!ALLOWED_TYPES.has(file.type)) {
    throw new Error('Unsupported file format. Please upload a JPEG, PNG, or WEBP photo.');
  }
  if (file.size > MAX_INPUT_BYTES) {
    throw new Error('Original image is larger than 15 MB. Please choose a smaller photo.');
  }

  const bitmapUrl = URL.createObjectURL(file);
  try {
    const img = await new Promise((resolve, reject) => {
      const el = new Image();
      el.onload = () => resolve(el);
      el.onerror = () => reject(new Error('Could not read the selected image file.'));
      el.src = bitmapUrl;
    });

    const scale = Math.min(1, maxDim / Math.max(img.width, img.height));
    const width = Math.max(1, Math.round(img.width * scale));
    const height = Math.max(1, Math.round(img.height * scale));

    const canvas = document.createElement('canvas');
    canvas.width = width;
    canvas.height = height;
    const ctx = canvas.getContext('2d');
    ctx.drawImage(img, 0, 0, width, height);

    const compressedBlob = await new Promise((resolve, reject) => {
      canvas.toBlob(
        (blob) => (blob ? resolve(blob) : reject(new Error('Image compression failed.'))),
        'image/jpeg',
        quality
      );
    });

    const previewUrl = canvas.toDataURL('image/jpeg', quality);

    // Prepare a grayscale + contrast-boosted canvas copy for cleaner OCR
    const ocrCanvas = document.createElement('canvas');
    ocrCanvas.width = width;
    ocrCanvas.height = height;
    const ocrCtx = ocrCanvas.getContext('2d');
    ocrCtx.filter = 'grayscale(100%) contrast(135%)';
    ocrCtx.drawImage(canvas, 0, 0);
    const ocrDataUrl = ocrCanvas.toDataURL('image/png');

    const compressedFile = new File([compressedBlob], 'label.jpg', { type: 'image/jpeg' });
    return {
      compressedFile,
      previewUrl,
      ocrDataUrl,
      width,
      height,
      sizeBytes: compressedFile.size,
    };
  } finally {
    URL.revokeObjectURL(bitmapUrl);
  }
}
