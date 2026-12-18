import { useEffect, useRef, useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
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
  Flashlight,
  Plus,
  ShieldCheck,
  ArrowRight,
  Clock,
} from 'lucide-react';
import { apiClient, extractApiError } from '../api/client';
import { useAuth } from '../api/AuthContext';
import { compressLabelImage } from '../services/imageCompress';
import { extractLabelText } from '../services/ocrWorker';
import { parseLabelText, splitIngredientsList } from '../services/labelParser';
import { decodeBarcodeFromFile, startLiveBarcodeCamera } from '../services/barcodeScanner';
import { PRODUCT_CATEGORIES } from '../constants/healthOptions';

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

const GRADE_PILL = {
  A: 'bg-[#15803D] text-white',
  B: 'bg-[#4D7C0F] text-white',
  C: 'bg-[#B45309] text-white',
  D: 'bg-[#C2410C] text-white',
  E: 'bg-[#B91C1C] text-white',
  'N/A': 'bg-[#64748B] text-white',
};

function toOptionalNum(val) {
  if (val === '' || val === null || val === undefined) return null;
  const n = Number(val);
  return Number.isFinite(n) && n >= 0 ? n : null;
}

export default function ScanPage() {
  const { user } = useAuth();
  const [searchParams, setSearchParams] = useSearchParams();
  const fileInputRef = useRef(null);
  const ocrFallbackRef = useRef(null);
  const extraPhotoRef = useRef(null);
  const cameraInputRef = useRef(null);
  const barcodeFileRef = useRef(null);
  const videoRef = useRef(null);
  const cameraCtrlRef = useRef(null);
  const navigate = useNavigate();

  const [scanMode, setScanMode] = useState('barcode'); // barcode | search | photo
  const [barcodeInput, setBarcodeInput] = useState('');
  const [searchQuery, setSearchQuery] = useState('');
  const [searchResults, setSearchResults] = useState([]);
  const [searching, setSearching] = useState(false);

  const [cameraActive, setCameraActive] = useState(false);
  const [torchSupported, setTorchSupported] = useState(false);
  const [torchOn, setTorchOn] = useState(false);

  const [compressedFile, setCompressedFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState('');
  const [offImageUrl, setOffImageUrl] = useState('');
  const [offMeta, setOffMeta] = useState({});

  const [stage, setStage] = useState('idle'); // idle | compressing | ocr | lookup | review | submitting
  const [ocrEngine, setOcrEngine] = useState('groq'); // groq | browser
  const [ocrProgress, setOcrProgress] = useState(0);
  const [ocrConfidence, setOcrConfidence] = useState(0);
  const [lowConfidence, setLowConfidence] = useState(false);
  const [incompleteOffWarning, setIncompleteOffWarning] = useState(false);
  const [dataSourceLabel, setDataSourceLabel] = useState('');
  const [error, setError] = useState('');
  const [recentScans, setRecentScans] = useState([]);

  // Editable structured fields
  const [productName, setProductName] = useState('');
  const [productCategory, setProductCategory] = useState('general');
  const [rawText, setRawText] = useState('');
  const [servingSize, setServingSize] = useState('100g');
  const [ingredientsText, setIngredientsText] = useState('');
  const [nutrition, setNutrition] = useState(EMPTY_NUTRITION);
  const [usePersonalized, setUsePersonalized] = useState(true);

  useEffect(() => {
    const codeParam = searchParams.get('barcode');
    if (codeParam && /^\d{8,14}$/.test(codeParam)) {
      setBarcodeInput(codeParam);
      setSearchParams({}, { replace: true });
      lookupBarcodeCode(codeParam);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    if (!user) {
      setRecentScans([]);
      return;
    }
    let active = true;
    apiClient
      .get('/scans?limit=3')
      .then((res) => {
        if (active) setRecentScans(res.data || []);
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, [user]);

  useEffect(() => {
    return () => {
      if (cameraCtrlRef.current) cameraCtrlRef.current.stop();
    };
  }, []);

  function stopBarcodeCamera() {
    if (cameraCtrlRef.current) {
      cameraCtrlRef.current.stop();
      cameraCtrlRef.current = null;
    }
    setCameraActive(false);
    setTorchSupported(false);
    setTorchOn(false);
  }

  async function handleToggleTorch() {
    if (!cameraCtrlRef.current) return;
    const next = await cameraCtrlRef.current.toggleTorch(!torchOn);
    setTorchOn(next);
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
      setOffImageUrl(p.product_image_url || '');
      setPreviewUrl(p.product_image_url || '');
      setOffMeta(p.off_meta || {});
      setProductName(p.product_name || '');
      setProductCategory(p.product_category || 'general');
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
      setDataSourceLabel(`Open Food Facts (${cleaned}${p.cached ? ' · cached' : ''})`);
      setIncompleteOffWarning(!p.has_ingredients || !p.has_nutrition);
      setStage('review');
    } catch (err) {
      setError(extractApiError(err, 'Could not find this barcode in Open Food Facts.'));
      setStage('idle');
    }
  }

  async function handleProductSearch(e) {
    e.preventDefault();
    const q = searchQuery.trim();
    if (q.length < 2) {
      setError('Enter at least 2 characters to search products.');
      return;
    }
    setError('');
    setSearching(true);
    try {
      const res = await apiClient.get(`/barcode/search?q=${encodeURIComponent(q)}&limit=8`);
      setSearchResults(res.data?.results || []);
      if (!res.data?.results?.length) {
        setError('No matching products found. Try a broader brand name or scan a barcode/photo.');
      }
    } catch (err) {
      setError(extractApiError(err, 'Product search failed.'));
    } finally {
      setSearching(false);
    }
  }

  async function handleStartBarcodeCamera() {
    setError('');
    setCameraActive(true);
    setTimeout(async () => {
      if (!videoRef.current) return;
      try {
        const ctrl = await startLiveBarcodeCamera(
          videoRef.current,
          (code) => {
            setBarcodeInput(code);
            lookupBarcodeCode(code);
          },
          () => {}
        );
        cameraCtrlRef.current = ctrl;
        setTorchSupported(ctrl.supportsTorch);
      } catch (err) {
        setCameraActive(false);
        setError(
          err?.message || 'Camera access was denied or unavailable. Try uploading a barcode photo or searching by name.'
        );
      }
    }, 60);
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

  function mergeExtractedIntoState(extracted, sourceText, merge = false) {
    if (extracted.product_name && (!merge || !productName)) {
      setProductName(extracted.product_name);
    }
    setRawText((prev) => (merge && prev ? `${prev}\n\n${extracted.raw_text || ''}` : extracted.raw_text || ''));
    setOcrConfidence(extracted.confidence ?? 90);
    setLowConfidence(Boolean(extracted.is_low_confidence));
    if (extracted.serving_size && (!merge || servingSize === '100g')) {
      setServingSize(extracted.serving_size);
    }
    const newIngs = (extracted.ingredients || []).join(', ');
    if (newIngs && (!merge || !ingredientsText.trim())) {
      setIngredientsText(newIngs);
    } else if (newIngs && merge && ingredientsText.trim()) {
      const merged = Array.from(
        new Set([...splitIngredientsList(ingredientsText), ...(extracted.ingredients || [])])
      );
      setIngredientsText(merged.join(', '));
    }

    setNutrition((prev) => {
      const n = extracted.nutrition || {};
      const pick = (key) => {
        if (n[key] !== null && n[key] !== undefined && n[key] !== '') return n[key];
        return merge ? prev[key] : '';
      };
      return {
        energy_kcal: pick('energy_kcal'),
        sugars_g: pick('sugars_g'),
        saturated_fat_g: pick('saturated_fat_g'),
        trans_fat_g: pick('trans_fat_g'),
        sodium_mg: pick('sodium_mg'),
        salt_g: pick('salt_g'),
        fibre_g: pick('fibre_g'),
        protein_g: pick('protein_g'),
        basis: n.basis || prev.basis || 'per_100g',
      };
    });
    setDataSourceLabel(sourceText);
  }

  async function processFile(file, { merge = false } = {}) {
    if (!file) return;
    setError('');
    setLowConfidence(false);
    setStage('compressing');
    setOcrEngine('groq');
    setOcrProgress(0);

    try {
      const compressed = await compressLabelImage(file);
      if (!merge || !compressedFile) setCompressedFile(compressed.compressedFile);
      if (!merge || !previewUrl) setPreviewUrl(compressed.previewUrl);

      setStage('ocr');
      try {
        const ocrForm = new FormData();
        ocrForm.append('image', compressed.compressedFile, 'label.jpg');
        const groqRes = await apiClient.post('/ocr/extract', ocrForm, {
          headers: { 'Content-Type': 'multipart/form-data' },
        });
        const g = groqRes.data;
        mergeExtractedIntoState(g, `Groq Vision OCR (${g.confidence ?? 90}% confidence)`, merge);
        setStage('review');
        return;
      } catch {
        setOcrEngine('browser');
      }

      const ocr = await extractLabelText(
        compressed.ocrDataUrl,
        (pct) => setOcrProgress(pct),
        compressed.ocrInvertedUrl
      );
      const parsed = parseLabelText(ocr.rawText);
      mergeExtractedIntoState(
        {
          raw_text: ocr.rawText,
          confidence: ocr.confidence,
          is_low_confidence: ocr.isLowConfidence,
          serving_size: parsed.serving_size,
          ingredients: parsed.ingredients,
          nutrition: parsed.nutrition,
        },
        `Browser OCR (${ocr.confidence}% confidence)`,
        merge
      );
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
    setOffImageUrl('');
    setOffMeta({});
    setStage('idle');
    setOcrProgress(0);
    setOcrConfidence(0);
    setLowConfidence(false);
    setIncompleteOffWarning(false);
    setDataSourceLabel('');
    setError('');
    setProductName('');
    setProductCategory('general');
    setRawText('');
    setServingSize('100g');
    setIngredientsText('');
    setNutrition(EMPTY_NUTRITION);
  }

  function loadDemoSample() {
    const sampleText =
      'Serving Size: 100g\n' +
      'Ingredients: Refined Wheat Flour (Maida), Sugar, Palm Oil, Whey Powder, Soy Lecithin (INS 322), Raising Agent (E500), Salt, Artificial Vanilla Flavour, Monk Fruit Extract.\n' +
      'May contain traces of peanuts and tree nuts.\n' +
      'Nutrition Facts per 100g: Energy 495 kcal, Sugars 28g, Saturated Fat 10.5g, Trans Fat 0.2g, Sodium 380 mg, Dietary Fibre 2.4g, Protein 6.2g';
    const parsed = parseLabelText(sampleText);
    setProductName('Sample Choco Cream Biscuit');
    setProductCategory('general');
    setOffImageUrl('');
    setOffMeta({});
    setRawText(sampleText);
    setOcrConfidence(96.0);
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
    const payload = {
      product_name: productName.trim() || 'Packaged Food Product',
      product_category: productCategory,
      raw_text: rawText.trim(),
      ocr_confidence: ocrConfidence,
      serving_size: servingSize.trim() || '100g',
      ingredients: splitIngredientsList(ingredientsText),
      product_image_url: compressedFile ? '' : offImageUrl,
      off_meta: offMeta,
      use_personalized_health: Boolean(user && usePersonalized),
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

    try {
      if (!user) {
        const res = await apiClient.post('/scans/quick', payload);
        navigate('/results/guest-preview', { state: { scan: res.data, isGuest: true } });
        return;
      }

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
    <div className="mx-auto max-w-6xl px-4 py-6 sm:py-8">
      <div className="grid gap-6 lg:grid-cols-[1fr_320px] items-start">
        {/* Main Column */}
        <div className="space-y-5 min-w-0">
          <div className="space-y-2">
            <div className="flex flex-wrap items-center gap-2">
              <span className="inline-flex items-center gap-1.5 rounded-full bg-[#E8F5EF] border border-[#B7DFCE] px-3 py-1 text-[11px] font-bold text-[#0F7657]">
                <ShieldCheck className="h-3.5 w-3.5" aria-hidden="true" />
                {user ? 'Personalized to your profile' : 'Guest Quick Scan — no login required'}
              </span>
            </div>
            <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight text-[#151B16]">
              Decode any packaged food label
            </h1>
            <p className="text-sm text-[#5A655D] max-w-[60ch]">
              Scan a barcode, search by product name, or snap the nutrition &amp; ingredients panel for deterministic Nutri-Score 2023 grading and allergen checks.
            </p>
          </div>

          {error && (
            <div
              role="alert"
              className="flex items-start gap-2.5 rounded-2xl border border-[#FECACA] bg-[#FEF2F2] p-3.5 text-sm text-[#991B1B]"
            >
              <AlertCircle className="h-5 w-5 shrink-0 mt-0.5 text-[#B91C1C]" aria-hidden="true" />
              <p>{error}</p>
            </div>
          )}

          {stage === 'idle' && (
            <div className="space-y-4 animate-fade-up">
              {/* Segmented mode control */}
              <div className="grid grid-cols-3 rounded-2xl bg-[#EEF1EB] p-1 border border-[#E2E6DE] text-xs sm:text-sm font-semibold">
                {[
                  { id: 'barcode', label: 'Barcode', icon: Barcode },
                  { id: 'search', label: 'Search', icon: Search },
                  { id: 'photo', label: 'Photo OCR', icon: Camera },
                ].map(({ id, label, icon: Icon }) => (
                  <button
                    key={id}
                    type="button"
                    onClick={() => {
                      if (id !== 'barcode') stopBarcodeCamera();
                      setScanMode(id);
                      setError('');
                    }}
                    className={`inline-flex items-center justify-center gap-1.5 rounded-xl py-2.5 min-h-[44px] transition ${
                      scanMode === id
                        ? 'bg-white text-[#151B16] shadow-xs border border-[#E2E6DE]'
                        : 'text-[#5A655D] hover:text-[#151B16]'
                    }`}
                  >
                    <Icon className="h-4 w-4" aria-hidden="true" />
                    <span>{label}</span>
                  </button>
                ))}
              </div>

              {scanMode === 'barcode' && (
                <section className="lab-card p-5 sm:p-6 space-y-5">
                  <div className="flex items-start gap-3.5">
                    <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-2xl bg-[#E8F5EF] text-[#0F7657]">
                      <Barcode className="h-5 w-5" aria-hidden="true" />
                    </div>
                    <div>
                      <h2 className="text-base sm:text-lg font-bold text-[#151B16]">
                        Scan or Enter Barcode
                      </h2>
                      <p className="text-xs sm:text-sm text-[#5A655D]">
                        Fetches nutrition, NOVA processing level, Eco-Score &amp; vegan/palm-oil tags from Open Food Facts.
                      </p>
                    </div>
                  </div>

                  {cameraActive && (
                    <div className="relative overflow-hidden rounded-2xl border border-[#151B16]/20 bg-[#151B16]">
                      <video ref={videoRef} className="w-full max-h-80 object-cover" muted playsInline />
                      {/* Viewfinder guide */}
                      <div className="pointer-events-none absolute inset-0 flex items-center justify-center">
                        <div className="w-64 h-36 rounded-2xl border-2 border-[#A7F3D0]/90 shadow-[0_0_0_999px_rgba(21,27,22,0.38)]" />
                      </div>
                      <div className="absolute right-3 top-3 flex gap-2">
                        {torchSupported && (
                          <button
                            type="button"
                            onClick={handleToggleTorch}
                            className={`inline-flex items-center gap-1 rounded-xl px-3 py-1.5 text-xs font-semibold ${
                              torchOn ? 'bg-[#FDE68A] text-[#78350F]' : 'bg-[#151B16]/80 text-white'
                            }`}
                          >
                            <Flashlight className="h-3.5 w-3.5" aria-hidden="true" />
                            {torchOn ? 'Flash On' : 'Flash'}
                          </button>
                        )}
                        <button
                          type="button"
                          onClick={stopBarcodeCamera}
                          className="inline-flex items-center gap-1 rounded-xl bg-[#151B16]/80 px-3 py-1.5 text-xs font-semibold text-white"
                        >
                          <X className="h-3.5 w-3.5" aria-hidden="true" /> Stop
                        </button>
                      </div>
                    </div>
                  )}

                  <div className="flex flex-wrap gap-2.5">
                    {!cameraActive && (
                      <button
                        type="button"
                        onClick={handleStartBarcodeCamera}
                        className="btn-primary inline-flex items-center gap-2 px-5 text-sm"
                      >
                        <Camera className="h-4 w-4" aria-hidden="true" />
                        Scan with Camera
                      </button>
                    )}
                    <button
                      type="button"
                      onClick={() => barcodeFileRef.current?.click()}
                      className="btn-secondary inline-flex items-center gap-2 px-4 text-sm"
                    >
                      <Upload className="h-4 w-4" aria-hidden="true" />
                      Upload Photo
                    </button>
                    <button
                      type="button"
                      onClick={() => {
                        setBarcodeInput('3017620422003');
                        lookupBarcodeCode('3017620422003');
                      }}
                      className="inline-flex items-center gap-1.5 rounded-xl border border-[#B7DFCE] bg-[#E8F5EF] px-4 text-sm font-semibold text-[#0F7657] hover:bg-[#D5EDE2] min-h-[44px]"
                    >
                      <Sparkles className="h-4 w-4" aria-hidden="true" />
                      Try Nutella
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
                    className="flex gap-2 border-t border-[#E2E6DE] pt-4"
                  >
                    <input
                      type="text"
                      inputMode="numeric"
                      aria-label="Barcode number"
                      value={barcodeInput}
                      onChange={(e) => setBarcodeInput(e.target.value)}
                      placeholder="Enter EAN / UPC digits (e.g. 8901450000123)"
                      className="input-lab flex-1 font-mono"
                    />
                    <button
                      type="submit"
                      className="inline-flex items-center gap-1.5 rounded-xl bg-[#151B16] px-5 text-sm font-semibold text-white hover:bg-[#2A332C] min-h-[42px]"
                    >
                      <Search className="h-4 w-4" aria-hidden="true" />
                      Lookup
                    </button>
                  </form>
                </section>
              )}

              {scanMode === 'search' && (
                <section className="lab-card p-5 sm:p-6 space-y-4">
                  <div className="flex items-start gap-3.5">
                    <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-2xl bg-[#E8F5EF] text-[#0F7657]">
                      <Search className="h-5 w-5" aria-hidden="true" />
                    </div>
                    <div>
                      <h2 className="text-base sm:text-lg font-bold text-[#151B16]">
                        Search Product by Name
                      </h2>
                      <p className="text-xs sm:text-sm text-[#5A655D]">
                        Check nutrition and allergens before you buy — no physical barcode needed.
                      </p>
                    </div>
                  </div>

                  <form onSubmit={handleProductSearch} className="flex gap-2">
                    <input
                      type="search"
                      aria-label="Product name search"
                      value={searchQuery}
                      onChange={(e) => setSearchQuery(e.target.value)}
                      placeholder="e.g. Quaker Oats, Oreo, Coca Cola, Amul Butter..."
                      className="input-lab flex-1"
                    />
                    <button type="submit" disabled={searching} className="btn-primary px-5 text-sm">
                      {searching ? <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" /> : 'Search'}
                    </button>
                  </form>

                  {searching && (
                    <div className="grid sm:grid-cols-2 gap-3 pt-1">
                      <div className="skeleton h-16" />
                      <div className="skeleton h-16" />
                    </div>
                  )}

                  {!searching && searchResults.length > 0 && (
                    <ul className="grid sm:grid-cols-2 gap-2.5 pt-1">
                      {searchResults.map((item) => (
                        <li key={item.barcode}>
                          <button
                            type="button"
                            onClick={() => lookupBarcodeCode(item.barcode)}
                            className="w-full flex items-center gap-3 rounded-xl border border-[#E2E6DE] bg-[#F6F7F4]/60 p-3 text-left hover:border-[#0F7657] hover:bg-white transition"
                          >
                            {item.image_url ? (
                              <img
                                src={item.image_url}
                                alt=""
                                className="h-12 w-12 shrink-0 rounded-lg object-cover bg-white border border-[#E2E6DE]"
                              />
                            ) : (
                              <div className="h-12 w-12 shrink-0 rounded-lg bg-[#EEF1EB] flex items-center justify-center text-[#5A655D]">
                                <Barcode className="h-5 w-5" aria-hidden="true" />
                              </div>
                            )}
                            <div className="min-w-0 flex-1">
                              <p className="text-sm font-bold text-[#151B16] truncate">{item.product_name}</p>
                              <p className="text-[11px] text-[#5A655D] font-mono">
                                {item.quantity || item.barcode}
                              </p>
                            </div>
                            {item.nutriscore_grade && (
                              <span
                                className={`flex h-7 w-7 shrink-0 items-center justify-center rounded-lg text-xs font-extrabold ${
                                  GRADE_PILL[item.nutriscore_grade] || GRADE_PILL['N/A']
                                }`}
                              >
                                {item.nutriscore_grade}
                              </span>
                            )}
                          </button>
                        </li>
                      ))}
                    </ul>
                  )}
                </section>
              )}

              {scanMode === 'photo' && (
                <section className="lab-card border-dashed border-2 border-[#CBD2C6] p-6 sm:p-8 text-center space-y-4">
                  <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-[#E8F5EF] text-[#0F7657]">
                    <Camera className="h-7 w-7" aria-hidden="true" />
                  </div>
                  <div>
                    <h2 className="text-lg font-bold text-[#151B16]">Upload or Capture Label Photo</h2>
                    <p className="mt-1 text-xs sm:text-sm text-[#5A655D] max-w-md mx-auto">
                      Uses Groq Vision AI with automatic offline browser OCR fallback. You can add a second photo (e.g. nutrition table) on the review screen.
                    </p>
                  </div>

                  <div className="flex flex-wrap items-center justify-center gap-2.5 pt-1">
                    <button
                      type="button"
                      onClick={() => cameraInputRef.current?.click()}
                      className="btn-primary inline-flex items-center gap-2 px-5 text-sm"
                    >
                      <Camera className="h-4 w-4" aria-hidden="true" />
                      Take Photo
                    </button>
                    <button
                      type="button"
                      onClick={() => fileInputRef.current?.click()}
                      className="btn-secondary inline-flex items-center gap-2 px-4 text-sm"
                    >
                      <Upload className="h-4 w-4" aria-hidden="true" />
                      Choose Image
                    </button>
                    <button
                      type="button"
                      onClick={loadDemoSample}
                      className="inline-flex items-center gap-1.5 rounded-xl border border-[#B7DFCE] bg-[#E8F5EF] px-4 text-sm font-semibold text-[#0F7657] hover:bg-[#D5EDE2] min-h-[44px]"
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
            <section aria-live="polite" className="lab-card p-8 text-center space-y-3 animate-fade-up">
              <Loader2 className="mx-auto h-8 w-8 animate-spin text-[#0F7657]" aria-hidden="true" />
              <p className="text-base font-bold text-[#151B16]">
                {stage === 'lookup'
                  ? 'Fetching product from Open Food Facts...'
                  : stage === 'compressing'
                    ? 'Optimizing photo size client-side...'
                    : ocrEngine === 'groq'
                      ? 'Reading label with Groq Vision AI...'
                      : `Reading label in browser OCR (${ocrProgress}%)...`}
              </p>
              {stage !== 'lookup' && (
                <div className="mx-auto h-2 w-full max-w-xs overflow-hidden rounded-full bg-[#EEF1EB]">
                  <div
                    className="h-full bg-[#0F7657] transition-all"
                    style={{
                      width: `${stage === 'compressing' ? 20 : ocrEngine === 'groq' ? 68 : Math.max(12, ocrProgress)}%`,
                    }}
                  />
                </div>
              )}
            </section>
          )}

          {(stage === 'review' || stage === 'submitting') && (
            <form onSubmit={handleSubmit} className="lab-card p-5 sm:p-6 space-y-5 animate-fade-up">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <h2 className="text-lg font-bold text-[#151B16]">Review Product Data</h2>
                  <p className="text-xs text-[#5A655D]">
                    Source: <strong className="text-[#151B16]">{dataSourceLabel}</strong> — edit anything before analyzing.
                  </p>
                </div>
                <div className="flex flex-wrap gap-2">
                  <button
                    type="button"
                    onClick={() => extraPhotoRef.current?.click()}
                    className="btn-secondary inline-flex items-center gap-1.5 px-3 text-xs min-h-[36px]"
                  >
                    <Plus className="h-3.5 w-3.5" aria-hidden="true" />
                    Add 2nd Photo
                  </button>
                  <input
                    ref={extraPhotoRef}
                    type="file"
                    accept="image/jpeg,image/png,image/webp"
                    className="hidden"
                    onChange={(e) => processFile(e.target.files?.[0], { merge: true })}
                  />
                  <button
                    type="button"
                    onClick={resetScan}
                    className="btn-secondary inline-flex items-center gap-1.5 px-3 text-xs min-h-[36px]"
                  >
                    <RotateCcw className="h-3.5 w-3.5" aria-hidden="true" />
                    Reset
                  </button>
                </div>
              </div>

              {lowConfidence && (
                <div role="alert" className="rounded-xl border border-[#FDE68A] bg-[#FFFBEB] p-3.5 text-sm text-[#92400E]">
                  <strong>Low read confidence ({ocrConfidence}%).</strong> Double-check the values below or retake in brighter lighting.
                </div>
              )}

              {incompleteOffWarning && (
                <div role="alert" className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[#FDE68A] bg-[#FFFBEB] p-3.5 text-sm text-[#92400E]">
                  <p>
                    <strong>Incomplete database record:</strong> Missing ingredients or nutrition facts. Snap the back label to fill them in.
                  </p>
                  <button
                    type="button"
                    onClick={() => ocrFallbackRef.current?.click()}
                    className="inline-flex items-center gap-1.5 rounded-xl bg-[#B45309] px-3 py-1.5 text-xs font-semibold text-white hover:bg-[#92400E]"
                  >
                    <Camera className="h-3.5 w-3.5" aria-hidden="true" />
                    Scan Back Label
                  </button>
                  <input
                    ref={ocrFallbackRef}
                    type="file"
                    accept="image/jpeg,image/png,image/webp"
                    className="hidden"
                    onChange={(e) => {
                      setIncompleteOffWarning(false);
                      processFile(e.target.files?.[0], { merge: true });
                    }}
                  />
                </div>
              )}

              {previewUrl && (
                <img
                  src={previewUrl}
                  alt="Product label or package preview"
                  className="max-h-52 w-full rounded-2xl border border-[#E2E6DE] object-contain bg-[#F6F7F4]"
                />
              )}

              <div className="grid gap-4 sm:grid-cols-3">
                <div className="sm:col-span-1">
                  <label htmlFor="product-name" className="block text-xs font-bold text-[#151B16] mb-1">
                    Product Name
                  </label>
                  <input
                    id="product-name"
                    type="text"
                    value={productName}
                    onChange={(e) => setProductName(e.target.value)}
                    placeholder="e.g. Rolled Oats"
                    className="input-lab"
                  />
                </div>
                <div>
                  <label htmlFor="product-category" className="block text-xs font-bold text-[#151B16] mb-1">
                    Category
                  </label>
                  <select
                    id="product-category"
                    value={productCategory}
                    onChange={(e) => setProductCategory(e.target.value)}
                    className="input-lab"
                  >
                    {PRODUCT_CATEGORIES.map((c) => (
                      <option key={c.value} value={c.value}>{c.label}</option>
                    ))}
                  </select>
                </div>
                <div>
                  <label htmlFor="serving-size" className="block text-xs font-bold text-[#151B16] mb-1">
                    Serving Size
                  </label>
                  <input
                    id="serving-size"
                    type="text"
                    value={servingSize}
                    onChange={(e) => setServingSize(e.target.value)}
                    placeholder="30g or 100g"
                    className="input-lab font-mono"
                  />
                </div>
              </div>

              <div>
                <label htmlFor="ingredients-input" className="block text-xs font-bold text-[#151B16] mb-1">
                  Ingredients (comma-separated)
                </label>
                <textarea
                  id="ingredients-input"
                  rows={3}
                  value={ingredientsText}
                  onChange={(e) => setIngredientsText(e.target.value)}
                  placeholder="Wheat flour, Sugar, Palm oil, Whey..."
                  className="input-lab"
                />
              </div>

              <div className="space-y-2.5">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-bold text-[#151B16]">Nutrition Values</span>
                  <select
                    aria-label="Nutrition basis"
                    value={nutrition.basis}
                    onChange={(e) => setNutrition((n) => ({ ...n, basis: e.target.value }))}
                    className="rounded-lg border border-[#D5DBD0] bg-white px-2.5 py-1 text-xs font-semibold text-[#151B16]"
                  >
                    <option value="per_100g">Per 100g / 100ml</option>
                    <option value="per_serving">Per Serving</option>
                  </select>
                </div>
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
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
                      <label htmlFor={`nut-${key}`} className="block text-[11px] font-semibold text-[#5A655D] mb-1">
                        {label}
                      </label>
                      <input
                        id={`nut-${key}`}
                        type="number"
                        step="0.01"
                        min="0"
                        value={nutrition[key]}
                        onChange={(e) => setNutrition((n) => ({ ...n, [key]: e.target.value }))}
                        className="input-lab font-mono text-xs sm:text-sm"
                      />
                    </div>
                  ))}
                </div>
              </div>

              <details className="text-xs text-[#5A655D]">
                <summary className="cursor-pointer font-semibold text-[#151B16]">
                  View / edit raw label text
                </summary>
                <textarea
                  rows={4}
                  value={rawText}
                  onChange={(e) => setRawText(e.target.value)}
                  className="input-lab mt-2 font-mono text-xs"
                />
              </details>

              {user && (
                <label
                  htmlFor="toggle-personalized-health"
                  className={`flex items-center justify-between gap-4 rounded-2xl border p-4 cursor-pointer transition ${
                    usePersonalized
                      ? 'border-[#B7DFCE] bg-[#E8F5EF]/70'
                      : 'border-[#E2E6DE] bg-[#F6F7F4]'
                  }`}
                >
                  <div className="min-w-0">
                    <p className="text-sm font-bold text-[#151B16]">
                      Use personalized medical conditions
                    </p>
                    <p className="mt-0.5 text-xs text-[#5A655D]">
                      {usePersonalized
                        ? 'On — report checks your saved medical conditions, dietary preferences, custom avoid list & family profiles.'
                        : 'Off — generates a general nutrition report without your personal medical conditions.'}
                    </p>
                  </div>
                  <span className="relative inline-flex shrink-0 items-center">
                    <input
                      id="toggle-personalized-health"
                      type="checkbox"
                      checked={usePersonalized}
                      onChange={(e) => setUsePersonalized(e.target.checked)}
                      className="peer sr-only"
                    />
                    <span className="h-6 w-11 rounded-full bg-[#CBD2C6] transition peer-checked:bg-[#0F7657]" />
                    <span className="pointer-events-none absolute left-0.5 top-0.5 h-5 w-5 rounded-full bg-white shadow-sm transition-transform peer-checked:translate-x-5" />
                  </span>
                </label>
              )}

              <button type="submit" disabled={stage === 'submitting'} className="btn-primary w-full text-sm">
                {stage === 'submitting'
                  ? 'Scoring & Analyzing...'
                  : user
                    ? 'Analyze Label & Save'
                    : 'Run Quick Guest Analysis'}
              </button>
            </form>
          )}
        </div>

        {/* Right Rail (Desktop context + shortcuts) */}
        <aside className="space-y-4">
          {user ? (
            <section className="lab-card p-5 space-y-3">
              <div className="flex items-center justify-between">
                <h2 className="text-xs font-bold uppercase tracking-wider text-[#5A655D]">
                  Active Guardrails
                </h2>
                <Link to="/profile" className="text-xs font-semibold text-[#0F7657] hover:underline">
                  Edit
                </Link>
              </div>
              <p className="text-sm font-bold text-[#151B16]">
                {user.fitness_goal?.replace(/_/g, ' ')}
              </p>
              <div className="flex flex-wrap gap-1.5">
                {(user.medical_conditions || []).map((c) => (
                  <span key={c} className="rounded-full bg-[#FEF2F2] border border-[#FECACA] px-2.5 py-0.5 text-[11px] font-semibold text-[#991B1B]">
                    {c}
                  </span>
                ))}
                {(user.dietary_preferences || []).map((d) => (
                  <span key={d} className="rounded-full bg-[#E8F5EF] border border-[#B7DFCE] px-2.5 py-0.5 text-[11px] font-semibold text-[#0F7657] capitalize">
                    {d.replace(/_/g, ' ')}
                  </span>
                ))}
                {(user.custom_avoid_ingredients || []).map((a) => (
                  <span key={a} className="rounded-full bg-[#FFFBEB] border border-[#FDE68A] px-2.5 py-0.5 text-[11px] font-semibold text-[#92400E]">
                    No {a}
                  </span>
                ))}
                {!user.medical_conditions?.length &&
                  !user.dietary_preferences?.length &&
                  !user.custom_avoid_ingredients?.length && (
                    <p className="text-xs text-[#5A655D]">
                      Add conditions, vegan/jain prefs, or custom avoid terms in your profile for tailored verdicts.
                    </p>
                  )}
              </div>
            </section>
          ) : (
            <section className="lab-card p-5 space-y-3">
              <h2 className="text-sm font-bold text-[#151B16]">Want personalized verdicts?</h2>
              <p className="text-xs text-[#5A655D] leading-relaxed">
                Sign in to save scan history, track daily calories &amp; macros, add family profiles, and flag conditions like PCOD, Diabetes, or Hypertension.
              </p>
              <Link to="/auth" className="btn-secondary w-full inline-flex items-center justify-center gap-1.5 text-xs min-h-[40px]">
                Create Free Account <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
              </Link>
            </section>
          )}

          {recentScans.length > 0 && (
            <section className="lab-card p-5 space-y-3">
              <div className="flex items-center justify-between">
                <h2 className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-[#5A655D]">
                  <Clock className="h-3.5 w-3.5" aria-hidden="true" />
                  Recent Scans
                </h2>
                <Link to="/history" className="text-xs font-semibold text-[#0F7657] hover:underline">
                  View all
                </Link>
              </div>
              <ul className="space-y-2">
                {recentScans.map((s) => (
                  <li key={s.id}>
                    <Link
                      to={`/results/${s.id}`}
                      className="flex items-center gap-2.5 rounded-xl border border-[#E2E6DE] bg-[#F6F7F4]/60 px-3 py-2 hover:bg-white hover:border-[#0F7657] transition"
                    >
                      <span
                        className={`flex h-7 w-7 shrink-0 items-center justify-center rounded-lg text-[11px] font-extrabold ${
                          GRADE_PILL[s.score_grade] || GRADE_PILL['N/A']
                        }`}
                      >
                        {s.score_grade}
                      </span>
                      <div className="min-w-0 flex-1">
                        <p className="text-xs font-bold text-[#151B16] truncate">{s.product_name}</p>
                        <p className="text-[10px] text-[#5A655D] font-mono">
                          {s.score_numeric != null ? `${s.score_numeric}/100` : 'No nutrition'}
                          {s.verdict ? ` · ${s.verdict}` : ''}
                        </p>
                      </div>
                    </Link>
                  </li>
                ))}
              </ul>
            </section>
          )}

          <section className="lab-card-soft p-4 space-y-2 text-xs text-[#4A554D]">
            <p className="font-bold text-[#151B16]">Best scan tips</p>
            <ul className="space-y-1.5 leading-relaxed">
              <li>• Prefer <strong>Barcode</strong> or <strong>Search</strong> for instant Nutri-Score + NOVA data.</li>
              <li>• For glossy wrappers, take one photo of ingredients and click <strong>Add 2nd Photo</strong> for nutrition.</li>
              <li>• Select <strong>Beverage</strong> category for drinks so sugar thresholds apply accurately.</li>
            </ul>
          </section>
        </aside>
      </div>
    </div>
  );
}
