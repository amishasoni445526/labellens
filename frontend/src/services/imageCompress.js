const ALLOWED_TYPES = new Set(['image/jpeg', 'image/png', 'image/webp']);
const MAX_INPUT_BYTES = 15 * 1024 * 1024;

/**
 * Create a high-pass inverted OCR image (for white text on dark/colored wrappers).
 * Called lazily ONLY when Groq Vision fails and browser Tesseract fallback runs.
 */
function buildInvertedHighPassUrl(sourceCanvas) {
  const w = sourceCanvas.width;
  const h = sourceCanvas.height;

  const grayCanvas = document.createElement('canvas');
  grayCanvas.width = w;
  grayCanvas.height = h;
  const grayCtx = grayCanvas.getContext('2d');
  grayCtx.filter = 'grayscale(100%)';
  grayCtx.drawImage(sourceCanvas, 0, 0);

  const blurCanvas = document.createElement('canvas');
  blurCanvas.width = w;
  blurCanvas.height = h;
  const blurCtx = blurCanvas.getContext('2d');
  blurCtx.filter = 'grayscale(100%) blur(18px)';
  blurCtx.drawImage(sourceCanvas, 0, 0);

  const fg = grayCtx.getImageData(0, 0, w, h);
  const bg = blurCtx.getImageData(0, 0, w, h);
  const out = grayCtx.createImageData(w, h);
  const fgData = fg.data;
  const bgData = bg.data;
  const outData = out.data;

  for (let i = 0; i < fgData.length; i += 4) {
    const diff = Math.max(0, fgData[i] - bgData[i]);
    const val = Math.max(0, 255 - Math.min(255, diff * 5));
    outData[i] = val;
    outData[i + 1] = val;
    outData[i + 2] = val;
    outData[i + 3] = 255;
  }

  grayCtx.putImageData(out, 0, 0);
  return grayCanvas.toDataURL('image/png');
}

/**
 * Fast client-side resize/JPEG compression (<=1600px).
 * Heavy Tesseract preprocessing canvases are deferred to prepareOcrCanvases()
 * so Groq Vision scans feel instant on mobile phones.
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
    const compressedFile = new File([compressedBlob], 'label.jpg', { type: 'image/jpeg' });
    return {
      compressedFile,
      previewUrl,
      width,
      height,
      sizeBytes: compressedFile.size,
    };
  } finally {
    URL.revokeObjectURL(bitmapUrl);
  }
}

/**
 * Lazy preprocessing helper for browser Tesseract.js fallback (dual polarity).
 */
export async function prepareOcrCanvases(previewUrl) {
  const img = await new Promise((resolve, reject) => {
    const el = new Image();
    el.onload = () => resolve(el);
    el.onerror = () => reject(new Error('Could not decode preview image for browser OCR.'));
    el.src = previewUrl;
  });

  const ocrScale = img.width < 1300 ? Math.min(2.5, 1440 / img.width) : 1;
  const ocrW = Math.round(img.width * ocrScale);
  const ocrH = Math.round(img.height * ocrScale);

  const ocrBaseCanvas = document.createElement('canvas');
  ocrBaseCanvas.width = ocrW;
  ocrBaseCanvas.height = ocrH;
  const ocrBaseCtx = ocrBaseCanvas.getContext('2d');
  ocrBaseCtx.imageSmoothingEnabled = true;
  ocrBaseCtx.imageSmoothingQuality = 'high';
  ocrBaseCtx.drawImage(img, 0, 0, ocrW, ocrH);

  const stdCanvas = document.createElement('canvas');
  stdCanvas.width = ocrW;
  stdCanvas.height = ocrH;
  const stdCtx = stdCanvas.getContext('2d');
  stdCtx.filter = 'grayscale(100%) contrast(140%)';
  stdCtx.drawImage(ocrBaseCanvas, 0, 0);

  return {
    ocrDataUrl: stdCanvas.toDataURL('image/png'),
    ocrInvertedUrl: buildInvertedHighPassUrl(ocrBaseCanvas),
  };
}
