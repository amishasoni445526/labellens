import { BrowserMultiFormatReader } from '@zxing/browser';

/**
 * Decode a 1D/2D product barcode (EAN-13, UPC-A, EAN-8, etc.) from an uploaded image File.
 */
export async function decodeBarcodeFromFile(file) {
  if (!file) {
    throw new Error('Please select an image containing a barcode.');
  }
  const reader = new BrowserMultiFormatReader();
  const objectUrl = URL.createObjectURL(file);
  try {
    const result = await reader.decodeFromImageUrl(objectUrl);
    return result.getText();
  } catch {
    throw new Error('Could not detect a clear barcode in this image. Try closer lighting or enter the barcode digits manually.');
  } finally {
    URL.revokeObjectURL(objectUrl);
  }
}

/**
 * Start live camera barcode scanning attached to a <video> element.
 * Returns { stop, toggleTorch, supportsTorch }.
 */
export async function startLiveBarcodeCamera(videoElement, onDetected, onError) {
  const reader = new BrowserMultiFormatReader();
  let stopped = false;

  const controls = await reader.decodeFromConstraints(
    { video: { facingMode: { ideal: 'environment' } } },
    videoElement,
    (result, err) => {
      if (stopped) return;
      if (result) {
        stopped = true;
        try {
          controls.stop();
        } catch {
          // ignore
        }
        onDetected(result.getText());
      } else if (err && err.name !== 'NotFoundException') {
        if (typeof onError === 'function') onError(err);
      }
    }
  );

  const track = videoElement?.srcObject?.getVideoTracks?.()[0];
  const caps = typeof track?.getCapabilities === 'function' ? track.getCapabilities() : {};
  const supportsTorch = Boolean(caps?.torch);

  return {
    supportsTorch,
    async toggleTorch(enabled) {
      if (!track || !supportsTorch) return false;
      try {
        await track.applyConstraints({ advanced: [{ torch: enabled }] });
        return enabled;
      } catch {
        return false;
      }
    },
    stop() {
      stopped = true;
      try {
        controls.stop();
      } catch {
        // ignore
      }
    },
  };
}
