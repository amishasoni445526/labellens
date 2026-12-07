import { useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Camera, Upload, RotateCcw, Sparkles, AlertCircle, Loader2 } from 'lucide-react';
import { apiClient, extractApiError } from '../api/client';
import { compressLabelImage } from '../services/imageCompress';
import { extractLabelText } from '../services/ocrWorker';
import { parseLabelText, splitIngredientsList } from '../services/labelParser';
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
  const navigate = useNavigate();

  const [compressedFile, setCompressedFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState('');
  const [stage, setStage] = useState('idle'); // idle | compressing | ocr | review | submitting
  const [ocrProgress, setOcrProgress] = useState(0);
  const [ocrConfidence, setOcrConfidence] = useState(0);
  const [lowConfidence, setLowConfidence] = useState(false);
  const [error, setError] = useState('');

  // Editable structured fields
  const [productName, setProductName] = useState('');
  const [rawText, setRawText] = useState('');
  const [servingSize, setServingSize] = useState('100g');
  const [ingredientsText, setIngredientsText] = useState('');
  const [nutrition, setNutrition] = useState(EMPTY_NUTRITION);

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
      setStage('review');
    } catch (err) {
      setError(err?.message || 'Failed to read image. Please try another photo.');
      setStage('idle');
    }
  }

  function resetScan() {
    setCompressedFile(null);
    setPreviewUrl('');
    setStage('idle');
    setOcrProgress(0);
    setOcrConfidence(0);
    setLowConfidence(false);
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
      setError('No label text found. Please retake the photo or enter label text manually.');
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
        <h1 className="text-2xl font-bold text-slate-900">Scan a Packaged Food Label</h1>
        <p className="mt-1 text-sm text-slate-600">
          OCR and AI explanations run directly in your browser (zero external LLM API calls).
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

      {(stage === 'compressing' || stage === 'ocr') && (
        <section aria-live="polite" className="rounded-2xl border border-slate-200 bg-white p-8 text-center shadow-xs">
          <Loader2 className="mx-auto h-8 w-8 animate-spin text-emerald-600" aria-hidden="true" />
          <p className="mt-3 text-base font-semibold text-slate-900">
            {stage === 'compressing'
              ? 'Compressing photo client-side...'
              : `Reading label text in your browser (${ocrProgress}%)...`}
          </p>
          <div className="mx-auto mt-3 h-2 w-full max-w-xs overflow-hidden rounded-full bg-slate-100">
            <div
              className="h-full bg-emerald-600 transition-all"
              style={{ width: `${stage === 'compressing' ? 20 : Math.max(10, ocrProgress)}%` }}
            />
          </div>
        </section>
      )}

      {(stage === 'review' || stage === 'submitting') && (
        <form onSubmit={handleSubmit} className="space-y-5 rounded-2xl border border-slate-200 bg-white p-5 sm:p-6 shadow-sm">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="text-lg font-bold text-slate-900">Review Extracted Label Data</h2>
              <p className="text-xs text-slate-500">
                Browser OCR confidence: <strong>{ocrConfidence}%</strong> — fix any typo before scoring.
              </p>
            </div>
            <button
              type="button"
              onClick={resetScan}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
            >
              <RotateCcw className="h-3.5 w-3.5" aria-hidden="true" />
              Retake Photo
            </button>
          </div>

          {lowConfidence && (
            <div role="alert" className="rounded-xl border border-amber-300 bg-amber-50 p-3.5 text-sm text-amber-900">
              <strong>Couldn&apos;t read this clearly ({ocrConfidence}% confidence).</strong> Please retake the photo in brighter lighting or edit the extracted fields manually below.
            </div>
          )}

          {previewUrl && (
            <img
              src={previewUrl}
              alt="Captured food label preview"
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
            <summary className="cursor-pointer font-medium text-slate-700">View / edit raw OCR text</summary>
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
