import { useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Camera,
  Upload,
  RotateCcw,
  Sparkles,
  AlertCircle,
  Loader2,
  Barcode,
  Search,
  X,
} from 'lucide-react';
import { apiClient, extractApiError } from '../api/client';
import { compressLabelImage } from '../services/imageCompress';
import { extractLabelText } from '../services/ocrWorker';
import { parseLabelText, splitIngredientsList } from '../services/labelParser';
import { decodeBarcodeFromFile, startLiveBarcodeCamera } from '../services/barcodeScanner';
import DisclaimerBanner from '../components/DisclaimerBanner';

const EMPTY_NUTRITION = {
  energy_kcal: '',
  sugars_g: '',
  saturated_fat_g: '',
  trans_fat_g: '',
  sodium_mg: '',
  salt_g: '',
  fibre_g: '',
  protein_g: '',
  basis: 'per_100g',
};

function toOptionalNum(val) {
  if (val === '' || val === null || val === undefined) return null;
  const n = Number(val);
  return Number.isFinite(n) && n >= 0 ? n : null;
}

export default function ScanPage() {
  const fileInputRef = useRef(null);
  const cameraInputRef = useRef(null);
  const barcodeFileRef = useRef(null);
  const videoRef = useRef(null);
  const stopCameraRef = useRef(null);
  const navigate = useNavigate();

  const [scanMode, setScanMode] = useState('barcode'); // barcode | photo
  const [barcodeInput, setBarcodeInput] = useState('');
  const [cameraActive, setCameraActive] = useState(false);

  const [compressedFile, setCompressedFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState('');
  const [stage, setStage] = useState('idle'); // idle | compressing | ocr | lookup | review | submitting
  const [ocrProgress, setOcrProgress] = useState(0);
  const [ocrConfidence, setOcrConfidence] = useState(0);
  const [lowConfidence, setLowConfidence] = useState(false);
  const [incompleteOffWarning, setIncompleteOffWarning] = useState(false);
  const [dataSourceLabel, setDataSourceLabel] = useState('');
  const [error, setError] = useState('');

  // Editable structured fields
  const [productName, setProductName] = useState('');
  const [rawText, setRawText] = useState('');
  const [servingSize, setServingSize] = useState('100g');
  const [ingredientsText, setIngredientsText] = useState('');
  const [nutrition, setNutrition] = useState(EMPTY_NUTRITION);

  useEffect(() => {
    return () => {
      if (stopCameraRef.current) stopCameraRef.current();
    };
  }, []);

  function stopBarcodeCamera() {
    if (stopCameraRef.current) {
      stopCameraRef.current();
      stopCameraRef.current = null;
    }
    setCameraActive(false);
  }

  async function lookupBarcodeCode(code) {
    const cleaned = (code || '').trim();
    if (!/^\d{8,14}$/.test(cleaned)) {
      setError('Please enter a valid 8–14 digit barcode (EAN-8, UPC-A, or EAN-13).');
      return;
    }
    stopBarcodeCamera();
    setError('');
    setStage('lookup');

    try {
      const res = await apiClient.get(`/barcode/${cleaned}`);
      const p = res.data;
      setCompressedFile(null);
      setPreviewUrl(p.product_image_url || '');
      setProductName(p.product_name || '');
      setRawText(p.raw_text || '');
      setOcrConfidence(100);
      setLowConfidence(false);
      setServingSize(p.serving_size || '100g');
      setIngredientsText((p.ingredients || []).join(', '));
      setNutrition({
        energy_kcal: p.nutrition?.energy_kcal ?? '',
        sugars_g: p.nutrition?.sugars_g ?? '',
        saturated_fat_g: p.nutrition?.saturated_fat_g ?? '',
        trans_fat_g: p.nutrition?.trans_fat_g ?? '',
        sodium_mg: p.nutrition?.sodium_mg ?? '',
        salt_g: p.nutrition?.salt_g ?? '',
        fibre_g: p.nutrition?.fibre_g ?? '',
        protein_g: p.nutrition?.protein_g ?? '',
        basis: p.nutrition?.basis || 'per_100g',
      });
      setDataSourceLabel(`Open Food Facts (Barcode ${cleaned})`);
      setIncompleteOffWarning(!p.has_ingredients || !p.has_nutrition);
      setStage('review');
    } catch (err) {
      setError(extractApiError(err, 'Could not find this barcode in Open Food Facts.'));
      setStage('idle');
    }
  }

  async function handleStartBarcodeCamera() {
    setError('');
    setCameraActive(true);
    // Wait a tick for <video> element to mount
    setTimeout(async () => {
      if (!videoRef.current) return;
      try {
        stopCameraRef.current = await startLiveBarcodeCamera(
          videoRef.current,
          (code) => {
            setBarcodeInput(code);
            lookupBarcodeCode(code);
          },
          () => {}
        );
      } catch (err) {
        setCameraActive(false);
        setError(err?.message || 'Camera access was denied or unavailable. Try uploading a barcode photo or typing the digits.');
      }
    }, 50);
  }

  async function handleBarcodeImage(file) {
    if (!file) return;
    setError('');
    setStage('lookup');
    try {
      const code = await decodeBarcodeFromFile(file);
      setBarcodeInput(code);
      await lookupBarcodeCode(code);
    } catch (err) {
      setError(err?.message || 'Could not detect barcode in the photo.');
      setStage('idle');
    }
  }

  async function processFile(file) {
    if (!file) return;
    setError('');
    setLowConfidence(false);
    setStage('compressing');
    setOcrProgress(0);

    try {
      const compressed = await compressLabelImage(file);
      setCompressedFile(compressed.compressedFile);
      setPreviewUrl(compressed.previewUrl);

      setStage('ocr');
      try {
        const ocrForm = new FormData();
        ocrForm.append('image', compressed.compressedFile, 'label.jpg');
        const groqRes = await apiClient.post('/ocr/extract', ocrForm, {
          headers: { 'Content-Type': 'multipart/form-data' },
        });
        const g = groqRes.data;
        if (g.product_name && !productName) setProductName(g.product_name);
        setRawText(g.raw_text || '');
        setOcrConfidence(g.confidence ?? 90);
        setLowConfidence(Boolean(g.is_low_confidence));
        setServingSize(g.serving_size || '100g');
        setIngredientsText((g.ingredients || []).join(', '));
        setNutrition({
          energy_kcal: g.nutrition?.energy_kcal ?? '',
          sugars_g: g.nutrition?.sugars_g ?? '',
          saturated_fat_g: g.nutrition?.saturated_fat_g ?? '',
          trans_fat_g: g.nutrition?.trans_fat_g ?? '',
          sodium_mg: g.nutrition?.sodium_mg ?? '',
          salt_g: g.nutrition?.salt_g ?? '',
          fibre_g: g.nutrition?.fibre_g ?? '',
          protein_g: g.nutrition?.protein_g ?? '',
          basis: g.nutrition?.basis || 'per_100g',
        });
        setDataSourceLabel(`Groq Vision OCR (${g.confidence ?? 90}% confidence)`);
        setStage('review');
        return;
      } catch {
        // Fallback to local browser Tesseract.js OCR if GROQ_API_KEY is unset or unavailable
      }

      const ocr = await extractLabelText(
        compressed.ocrDataUrl,
        (pct) => setOcrProgress(pct),
        compressed.ocrInvertedUrl
      );
      setRawText(ocr.rawText);
      setOcrConfidence(ocr.confidence);
      setLowConfidence(ocr.isLowConfidence);

      const parsed = parseLabelText(ocr.rawText);
      setServingSize(parsed.serving_size || '100g');
      setIngredientsText(parsed.ingredients.join(', '));
      setNutrition({
        energy_kcal: parsed.nutrition.energy_kcal ?? '',
        sugars_g: parsed.nutrition.sugars_g ?? '',
        saturated_fat_g: parsed.nutrition.saturated_fat_g ?? '',
        trans_fat_g: parsed.nutrition.trans_fat_g ?? '',
        sodium_mg: parsed.nutrition.sodium_mg ?? '',
        salt_g: parsed.nutrition.salt_g ?? '',
        fibre_g: parsed.nutrition.fibre_g ?? '',
        protein_g: parsed.nutrition.protein_g ?? '',
        basis: parsed.nutrition.basis || 'per_100g',
      });
      setDataSourceLabel(`Browser OCR (${ocr.confidence}% confidence)`);
      setStage('review');
    } catch (err) {
      setError(err?.message || 'Failed to read image. Please try another photo.');
      setStage('idle');
    }
  }

  function resetScan() {
    stopBarcodeCamera();
    setCompressedFile(null);
    setPreviewUrl('');
    setStage('idle');
    setOcrProgress(0);
    setOcrConfidence(0);
    setLowConfidence(false);
    setIncompleteOffWarning(false);
    setDataSourceLabel('');
    setError('');
    setProductName('');
    setRawText('');
    setServingSize('100g');
    setIngredientsText('');
    setNutrition(EMPTY_NUTRITION);
  }

  function loadDemoSample() {
    const sampleText =
      'Serving Size: 100g\n' +
      'Ingredients: Refined Wheat Flour (Maida), Sugar, Palm Oil, Whey Powder, Soy Lecithin (INS 322), Raising Agent (E500), Salt, Artificial Vanilla Flavour, Monk Fruit Extract\n' +
      'Nutrition Facts per 100g: Energy 495 kcal, Sugars 28g, Saturated Fat 10.5g, Trans Fat 0.2g, Sodium 380 mg, Dietary Fibre 2.4g, Protein 6.2g';
    const parsed = parseLabelText(sampleText);
    setProductName('Sample Choco Cream Biscuit');
    setRawText(sampleText);
    setOcrConfidence(94.0);
    setLowConfidence(false);
    setDataSourceLabel('Sample Label');
    setServingSize(parsed.serving_size);
    setIngredientsText(parsed.ingredients.join(', '));
    setNutrition({
      energy_kcal: parsed.nutrition.energy_kcal ?? '',
      sugars_g: parsed.nutrition.sugars_g ?? '',
      saturated_fat_g: parsed.nutrition.saturated_fat_g ?? '',
      trans_fat_g: parsed.nutrition.trans_fat_g ?? '',
      sodium_mg: parsed.nutrition.sodium_mg ?? '',
      salt_g: parsed.nutrition.salt_g ?? '',
      fibre_g: parsed.nutrition.fibre_g ?? '',
      protein_g: parsed.nutrition.protein_g ?? '',
      basis: 'per_100g',
    });
    setStage('review');
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setError('');
    if (!rawText.trim() || rawText.trim().length < 5) {
      setError('No label text found. Please scan again or enter label text manually.');
      return;
    }

    setStage('submitting');
    try {
      const payload = {
        product_name: productName.trim() || 'Packaged Food Product',
        raw_text: rawText.trim(),
        ocr_confidence: ocrConfidence,
        serving_size: servingSize.trim() || '100g',
        ingredients: splitIngredientsList(ingredientsText),
        nutrition: {
          energy_kcal: toOptionalNum(nutrition.energy_kcal),
          sugars_g: toOptionalNum(nutrition.sugars_g),
          saturated_fat_g: toOptionalNum(nutrition.saturated_fat_g),
          trans_fat_g: toOptionalNum(nutrition.trans_fat_g),
          sodium_mg: toOptionalNum(nutrition.sodium_mg),
          salt_g: toOptionalNum(nutrition.salt_g),
          fibre_g: toOptionalNum(nutrition.fibre_g),
          protein_g: toOptionalNum(nutrition.protein_g),
          basis: nutrition.basis,
        },
      };

      const formData = new FormData();
      formData.append('payload', JSON.stringify(payload));
      if (compressedFile) {
        formData.append('image', compressedFile, 'label.jpg');
      }

      const res = await apiClient.post('/scans', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      navigate(`/results/${res.data.id}`, { state: { scan: res.data } });
    } catch (err) {
      setError(extractApiError(err, 'Could not analyze and save scan.'));
      setStage('review');
    }
  }

  return (
    <div className="mx-auto max-w-3xl px-4 py-6 space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Analyze a Packaged Food Product</h1>
        <p className="mt-1 text-sm text-slate-600">
          Scan a product barcode via Open Food Facts for exact data, or use in-browser Photo OCR.
        </p>
      </div>

      <DisclaimerBanner />

      {error && (
        <div role="alert" className="flex items-start gap-2 rounded-xl border border-rose-200 bg-rose-50 p-3.5 text-sm text-rose-800">
          <AlertCircle className="h-5 w-5 shrink-0 mt-0.5 text-rose-600" aria-hidden="true" />
          <p>{error}</p>
        </div>
      )}

      {stage === 'idle' && (
        <div className="space-y-4">
          <div className="grid grid-cols-2 rounded-xl bg-slate-200/70 p-1 text-sm font-semibold">
            <button
              type="button"
              onClick={() => { setScanMode('barcode'); setError(''); }}
              className={`inline-flex items-center justify-center gap-2 rounded-lg py-2 transition ${
                scanMode === 'barcode' ? 'bg-white text-slate-900 shadow-xs' : 'text-slate-600'
              }`}
            >
              <Barcode className="h-4 w-4" aria-hidden="true" />
              Barcode Scan (Recommended)
            </button>
            <button
              type="button"
              onClick={() => { stopBarcodeCamera(); setScanMode('photo'); setError(''); }}
              className={`inline-flex items-center justify-center gap-2 rounded-lg py-2 transition ${
                scanMode === 'photo' ? 'bg-white text-slate-900 shadow-xs' : 'text-slate-600'
              }`}
            >
              <Camera className="h-4 w-4" aria-hidden="true" />
              Photo Label (OCR)
            </button>
          </div>

          {scanMode === 'barcode' ? (
            <section className="rounded-2xl border border-slate-200 bg-white p-6 space-y-5 shadow-xs">
              <div className="text-center">
                <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-2xl bg-emerald-50 text-emerald-700">
                  <Barcode className="h-6 w-6" aria-hidden="true" />
                </div>
                <h2 className="mt-3 text-lg font-semibold text-slate-900">
                  Scan or Enter Product Barcode
                </h2>
                <p className="mt-1 text-xs sm:text-sm text-slate-500">
                  Fetches verified nutrition facts &amp; ingredients from Open Food Facts without OCR errors.
                </p>
              </div>

              {cameraActive && (
                <div className="relative overflow-hidden rounded-xl border border-slate-300 bg-black">
                  <video ref={videoRef} className="w-full max-h-72 object-cover" muted playsInline />
                  <button
                    type="button"
                    onClick={stopBarcodeCamera}
                    className="absolute right-2 top-2 inline-flex items-center gap-1 rounded-lg bg-slate-900/80 px-2.5 py-1 text-xs font-medium text-white"
                  >
                    <X className="h-3.5 w-3.5" aria-hidden="true" /> Stop Camera
                  </button>
                </div>
              )}

              <div className="flex flex-wrap items-center justify-center gap-3">
                {!cameraActive && (
                  <button
                    type="button"
                    onClick={handleStartBarcodeCamera}
                    className="inline-flex items-center gap-2 rounded-xl bg-emerald-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-emerald-700"
                  >
                    <Camera className="h-4 w-4" aria-hidden="true" />
                    Scan with Camera
                  </button>
                )}
                <button
                  type="button"
                  onClick={() => barcodeFileRef.current?.click()}
                  className="inline-flex items-center gap-2 rounded-xl border border-slate-300 bg-white px-4 py-2.5 text-sm font-semibold text-slate-700 hover:bg-slate-50"
                >
                  <Upload className="h-4 w-4" aria-hidden="true" />
                  Upload Barcode Photo
                </button>
                <button
                  type="button"
                  onClick={() => { setBarcodeInput('3017620422003'); lookupBarcodeCode('3017620422003'); }}
                  className="inline-flex items-center gap-1.5 rounded-xl border border-indigo-200 bg-indigo-50 px-3.5 py-2.5 text-sm font-medium text-indigo-700 hover:bg-indigo-100"
                >
                  <Sparkles className="h-4 w-4" aria-hidden="true" />
                  Try Nutella (3017620422003)
                </button>
              </div>

              <input
                ref={barcodeFileRef}
                type="file"
                accept="image/jpeg,image/png,image/webp"
                className="hidden"
                onChange={(e) => handleBarcodeImage(e.target.files?.[0])}
              />

              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  lookupBarcodeCode(barcodeInput);
                }}
                className="flex gap-2 border-t border-slate-100 pt-4"
              >
                <input
                  type="text"
                  inputMode="numeric"
                  aria-label="Barcode number"
                  value={barcodeInput}
                  onChange={(e) => setBarcodeInput(e.target.value)}
                  placeholder="Or type EAN / UPC barcode digits (e.g. 8901450000123)"
                  className="flex-1 rounded-xl border border-slate-300 px-3 py-2 text-sm"
                />
                <button
                  type="submit"
                  className="inline-flex items-center gap-1.5 rounded-xl bg-slate-900 px-4 py-2 text-sm font-semibold text-white hover:bg-slate-800"
                >
                  <Search className="h-4 w-4" aria-hidden="true" />
                  Lookup
                </button>
              </form>
            </section>
          ) : (
            <section className="rounded-2xl border-2 border-dashed border-slate-300 bg-white p-8 text-center">
              <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-emerald-50 text-emerald-700">
                <Upload className="h-7 w-7" aria-hidden="true" />
              </div>
              <h2 className="mt-4 text-lg font-semibold text-slate-900">
                Upload or capture a food label photo
              </h2>
              <p className="mt-1 text-xs sm:text-sm text-slate-500">
                Supports JPEG, PNG, and WEBP. Images are resized to &le;1600px client-side before upload.
              </p>

              <div className="mt-6 flex flex-wrap items-center justify-center gap-3">
                <button
                  type="button"
                  onClick={() => cameraInputRef.current?.click()}
                  className="inline-flex items-center gap-2 rounded-xl bg-emerald-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-emerald-700"
                >
                  <Camera className="h-4 w-4" aria-hidden="true" />
                  Take Photo
                </button>
                <button
                  type="button"
                  onClick={() => fileInputRef.current?.click()}
                  className="inline-flex items-center gap-2 rounded-xl border border-slate-300 bg-white px-4 py-2.5 text-sm font-semibold text-slate-700 hover:bg-slate-50"
                >
                  <Upload className="h-4 w-4" aria-hidden="true" />
                  Choose Image
                </button>
                <button
                  type="button"
                  onClick={loadDemoSample}
                  className="inline-flex items-center gap-1.5 rounded-xl border border-indigo-200 bg-indigo-50 px-3.5 py-2.5 text-sm font-medium text-indigo-700 hover:bg-indigo-100"
                >
                  <Sparkles className="h-4 w-4" aria-hidden="true" />
                  Try Sample Label
                </button>
              </div>

              <input
                ref={cameraInputRef}
                type="file"
                accept="image/jpeg,image/png,image/webp"
                capture="environment"
                className="hidden"
                onChange={(e) => processFile(e.target.files?.[0])}
              />
              <input
                ref={fileInputRef}
                type="file"
                accept="image/jpeg,image/png,image/webp"
                className="hidden"
                onChange={(e) => processFile(e.target.files?.[0])}
              />
            </section>
          )}
        </div>
      )}

      {(stage === 'compressing' || stage === 'ocr' || stage === 'lookup') && (
        <section aria-live="polite" className="rounded-2xl border border-slate-200 bg-white p-8 text-center shadow-xs">
          <Loader2 className="mx-auto h-8 w-8 animate-spin text-emerald-600" aria-hidden="true" />
          <p className="mt-3 text-base font-semibold text-slate-900">
            {stage === 'lookup'
              ? 'Looking up product in Open Food Facts...'
              : stage === 'compressing'
                ? 'Compressing photo client-side...'
                : `Reading label text in your browser (${ocrProgress}%)...`}
          </p>
          {stage !== 'lookup' && (
            <div className="mx-auto mt-3 h-2 w-full max-w-xs overflow-hidden rounded-full bg-slate-100">
              <div
                className="h-full bg-emerald-600 transition-all"
                style={{ width: `${stage === 'compressing' ? 20 : Math.max(10, ocrProgress)}%` }}
              />
            </div>
          )}
        </section>
      )}

      {(stage === 'review' || stage === 'submitting') && (
        <form onSubmit={handleSubmit} className="space-y-5 rounded-2xl border border-slate-200 bg-white p-5 sm:p-6 shadow-sm">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="text-lg font-bold text-slate-900">Review Product Label Data</h2>
              <p className="text-xs text-slate-500">
                Source: <strong>{dataSourceLabel || `${ocrConfidence}% confidence`}</strong> — verify or edit before scoring.
              </p>
            </div>
            <button
              type="button"
              onClick={resetScan}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
            >
              <RotateCcw className="h-3.5 w-3.5" aria-hidden="true" />
              New Scan
            </button>
          </div>

          {lowConfidence && (
            <div role="alert" className="rounded-xl border border-amber-300 bg-amber-50 p-3.5 text-sm text-amber-900">
              <strong>Couldn&apos;t read this clearly ({ocrConfidence}% confidence).</strong> Please retake the photo in brighter lighting or edit the extracted fields manually below.
            </div>
          )}

          {incompleteOffWarning && (
            <div role="alert" className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-amber-300 bg-amber-50 p-3.5 text-sm text-amber-900">
              <p>
                <strong>Incomplete Open Food Facts entry:</strong> Someone uploaded this product&apos;s photo, but its ingredients or nutrition table are missing in the community database.
              </p>
              <button
                type="button"
                onClick={() => fileInputRef.current?.click()}
                className="inline-flex items-center gap-1.5 rounded-lg bg-amber-700 px-3 py-1.5 text-xs font-semibold text-white hover:bg-amber-800"
              >
                <Camera className="h-3.5 w-3.5" aria-hidden="true" />
                Scan Back Label (OCR) to Fill
              </button>
              <input
                ref={fileInputRef}
                type="file"
                accept="image/jpeg,image/png,image/webp"
                className="hidden"
                onChange={(e) => {
                  setIncompleteOffWarning(false);
                  processFile(e.target.files?.[0]);
                }}
              />
            </div>
          )}

          {previewUrl && (
            <img
              src={previewUrl}
              alt="Product label or package preview"
              className="max-h-56 w-full rounded-xl border border-slate-200 object-contain bg-slate-50"
            />
          )}

          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label htmlFor="product-name" className="block text-xs font-semibold text-slate-700">
                Product Name
              </label>
              <input
                id="product-name"
                type="text"
                value={productName}
                onChange={(e) => setProductName(e.target.value)}
                placeholder="e.g. Multigrain Crackers"
                className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label htmlFor="serving-size" className="block text-xs font-semibold text-slate-700">
                Serving Size
              </label>
              <input
                id="serving-size"
                type="text"
                value={servingSize}
                onChange={(e) => setServingSize(e.target.value)}
                placeholder="100g or 30g"
                className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
          </div>

          <div>
            <label htmlFor="ingredients-input" className="block text-xs font-semibold text-slate-700">
              Ingredients (comma-separated)
            </label>
            <textarea
              id="ingredients-input"
              rows={3}
              value={ingredientsText}
              onChange={(e) => setIngredientsText(e.target.value)}
              placeholder="Wheat flour, Sugar, Palm oil, Whey..."
              className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
            />
          </div>

          <div>
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold text-slate-700">Nutrition Values</span>
              <select
                aria-label="Nutrition basis"
                value={nutrition.basis}
                onChange={(e) => setNutrition((n) => ({ ...n, basis: e.target.value }))}
                className="rounded-lg border border-slate-300 px-2 py-1 text-xs"
              >
                <option value="per_100g">Per 100g / 100ml</option>
                <option value="per_serving">Per Serving</option>
              </select>
            </div>
            <div className="mt-2 grid grid-cols-2 sm:grid-cols-4 gap-3">
              {[
                ['energy_kcal', 'Energy (kcal)'],
                ['sugars_g', 'Sugars (g)'],
                ['saturated_fat_g', 'Sat. Fat (g)'],
                ['trans_fat_g', 'Trans Fat (g)'],
                ['sodium_mg', 'Sodium (mg)'],
                ['salt_g', 'Salt (g)'],
                ['fibre_g', 'Fibre (g)'],
                ['protein_g', 'Protein (g)'],
              ].map(([key, label]) => (
                <div key={key}>
                  <label htmlFor={`nut-${key}`} className="block text-[11px] font-medium text-slate-600">
                    {label}
                  </label>
                  <input
                    id={`nut-${key}`}
                    type="number"
                    step="0.01"
                    min="0"
                    value={nutrition[key]}
                    onChange={(e) => setNutrition((n) => ({ ...n, [key]: e.target.value }))}
                    className="mt-1 w-full rounded-lg border border-slate-300 px-2.5 py-1.5 text-sm"
                  />
                </div>
              ))}
            </div>
          </div>

          <details className="text-xs text-slate-600">
            <summary className="cursor-pointer font-medium text-slate-700">View / edit raw label text</summary>
            <textarea
              rows={4}
              value={rawText}
              onChange={(e) => setRawText(e.target.value)}
              className="mt-2 w-full rounded-xl border border-slate-300 p-2.5 font-mono text-xs"
            />
          </details>

          <button
            type="submit"
            disabled={stage === 'submitting'}
            className="w-full rounded-xl bg-emerald-600 py-3 text-sm font-semibold text-white hover:bg-emerald-700 disabled:opacity-60"
          >
            {stage === 'submitting' ? 'Scoring & Saving...' : 'Analyze Label & Save'}
          </button>
        </form>
      )}
    </div>
  );
}
