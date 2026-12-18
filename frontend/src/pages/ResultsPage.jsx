import { useEffect, useState } from 'react';
import { Link, useLocation, useNavigate, useParams } from 'react-router-dom';
import {
  ArrowLeft,
  Bot,
  Loader2,
  AlertTriangle,
  Star,
  RefreshCw,
  Pencil,
  Send,
  Sparkles,
  Check,
  X,
  ArrowRightLeft,
  Share2,
  BadgeCheck,
  Minimize2,
  Maximize2,
} from 'lucide-react';
import { apiClient, extractApiError } from '../api/client';
import { useAuth } from '../api/AuthContext';
import { splitIngredientsList } from '../services/labelParser';
import { PRODUCT_CATEGORIES } from '../constants/healthOptions';
import ScoreBadge from '../components/ScoreBadge';
import AllergenAlert from '../components/AllergenAlert';
import IngredientCard from '../components/IngredientCard';
import CustomHealthReportCard from '../components/CustomHealthReportCard';
import PortionCalculatorCard from '../components/PortionCalculatorCard';
import ShoppingLinks from '../components/ShoppingLinks';
import SimpleReportSummary from '../components/SimpleReportSummary';

const STARTER_QUESTIONS = [
  'Is this a good post-workout snack?',
  'Can I eat this with my health profile?',
  'What is the main concern in these ingredients?',
];

const CLAIM_PRESETS = [
  'No Added Sugar',
  'High Protein',
  'Multigrain',
  'Zero Trans Fat',
  'Low Sodium',
  'High Fibre',
  'Natural',
  'Baked / Not Fried',
];

const CLAIM_STYLE = {
  verified: 'bg-[#ECFDF3] border-[#BBF7D0] text-[#15803D]',
  caution: 'bg-[#FFFBEB] border-[#FDE68A] text-[#B45309]',
  misleading: 'bg-[#FEF2F2] border-[#FECACA] text-[#B91C1C]',
};

function toOptionalNum(val) {
  if (val === '' || val === null || val === undefined) return null;
  const n = Number(val);
  return Number.isFinite(n) && n >= 0 ? n : null;
}

export default function ResultsPage() {
  const { id } = useParams();
  const location = useLocation();
  const navigate = useNavigate();
  const { user } = useAuth();
  const isGuest = id === 'guest-preview' || Boolean(location.state?.isGuest);
  const initialScan = location.state?.scan?.id === id ? location.state.scan : null;

  const [scan, setScan] = useState(initialScan);
  const [loading, setLoading] = useState(!initialScan && !isGuest);
  const [error, setError] = useState('');
  const [shareMsg, setShareMsg] = useState('');
  const [simpleView, setSimpleView] = useState(() => {
    try {
      return localStorage.getItem('labellens_simple_view') === '1';
    } catch {
      return false;
    }
  });

  function toggleSimpleView() {
    setSimpleView((prev) => {
      const next = !prev;
      try {
        localStorage.setItem('labellens_simple_view', next ? '1' : '0');
      } catch {
        // ignore storage errors
      }
      return next;
    });
  }

  const [aiStatus, setAiStatus] = useState('idle');
  const [aiProgress, setAiProgress] = useState('');

  const [alternatives, setAlternatives] = useState([]);
  const [loadingAlts, setLoadingAlts] = useState(false);

  const [reanalyzing, setReanalyzing] = useState(false);
  const [editOpen, setEditOpen] = useState(false);
  const [editForm, setEditForm] = useState({
    product_name: '',
    product_category: 'general',
    serving_size: '100g',
    ingredients: '',
    nutrition: { basis: 'per_100g' },
  });
  const [savingEdit, setSavingEdit] = useState(false);

  // Claim Buster
  const [selectedClaims, setSelectedClaims] = useState([]);
  const [customClaim, setCustomClaim] = useState('');
  const [claimResults, setClaimResults] = useState([]);
  const [checkingClaims, setCheckingClaims] = useState(false);

  // Ask AI Q&A
  const [question, setQuestion] = useState('');
  const [qaHistory, setQaHistory] = useState([]);
  const [asking, setAsking] = useState(false);

  // Skip redundant GET when ScanPage just passed fresh state for this exact scan ID
  useEffect(() => {
    if (isGuest) {
      setLoading(false);
      return;
    }
    if (location.state?.scan?.id === id) {
      setScan(location.state.scan);
      setLoading(false);
      return;
    }
    let active = true;
    setLoading(true);
    apiClient
      .get(`/scans/${id}`)
      .then((res) => {
        if (active) setScan(res.data);
      })
      .catch((err) => {
        if (active) setError(extractApiError(err, 'Could not load scan results.'));
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [id, isGuest, location.state?.scan]);

  // Refetch alternatives whenever verdict OR is_personalized mode changes!
  useEffect(() => {
    if (!scan || isGuest || !user) return;
    if (scan.score_grade && ['A', 'B'].includes(scan.score_grade) && scan.health_report?.verdict === 'Safe') {
      setAlternatives([]);
      return;
    }
    let active = true;
    setLoadingAlts(true);
    apiClient
      .get(`/scans/${scan.id}/alternatives`)
      .then((res) => {
        if (active) setAlternatives(res.data?.alternatives || []);
      })
      .catch(() => {})
      .finally(() => {
        if (active) setLoadingAlts(false);
      });
    return () => {
      active = false;
    };
  }, [scan?.id, scan?.score_grade, scan?.health_report?.verdict, scan?.health_report?.is_personalized, isGuest, user]);

  async function handleShareSummary() {
    if (!scan) return;
    const verdict = scan.health_report?.verdict || 'Limit';
    const text =
      `LabelLens Check: ${scan.product_name}\n` +
      `Nutri-Score: ${scan.score_grade}${scan.score_numeric != null ? ` (${scan.score_numeric}/100)` : ''}\n` +
      `Verdict: ${verdict} — ${scan.health_report?.headline || ''}\n` +
      (scan.health_report?.safe_serving_grams != null
        ? `Max safe serving: ${scan.health_report.safe_serving_grams}g/day\n`
        : '') +
      (scan.allergens?.length
        ? `Flags: ${scan.allergens.map((a) => a.allergen).join(', ')}\n`
        : '');

    try {
      if (navigator.share) {
        await navigator.share({ title: `LabelLens: ${scan.product_name}`, text });
        setShareMsg('Shared!');
      } else if (navigator.clipboard) {
        await navigator.clipboard.writeText(text);
        setShareMsg('Summary copied!');
      }
      setTimeout(() => setShareMsg(''), 2500);
    } catch {
      // user cancelled share
    }
  }

  async function handleToggleFavorite() {
    if (!scan || isGuest) return;
    try {
      const res = await apiClient.patch(`/scans/${scan.id}`, { is_favorite: !scan.is_favorite });
      setScan(res.data);
    } catch (err) {
      setError(extractApiError(err, 'Could not update favorite.'));
    }
  }

  async function handleTogglePersonalized(nextValue) {
    if (!scan || isGuest) return;
    setReanalyzing(true);
    setError('');
    try {
      const res = await apiClient.patch(`/scans/${scan.id}`, {
        use_personalized_health: nextValue,
        reanalyze_health: true,
      });
      setScan(res.data);
    } catch (err) {
      setError(extractApiError(err, 'Could not update report mode.'));
    } finally {
      setReanalyzing(false);
    }
  }

  async function handleReanalyze() {
    if (!scan || isGuest) return;
    setReanalyzing(true);
    setError('');
    try {
      const res = await apiClient.patch(`/scans/${scan.id}`, { reanalyze_health: true });
      setScan(res.data);
    } catch (err) {
      setError(extractApiError(err, 'Could not re-analyze scan.'));
    } finally {
      setReanalyzing(false);
    }
  }

  function openEditModal() {
    if (!scan) return;
    const n = scan.nutrition || {};
    setEditForm({
      product_name: scan.product_name || '',
      product_category: scan.product_category || 'general',
      serving_size: scan.serving_size || '100g',
      ingredients: (scan.ingredients || []).map((i) => i.raw_name).join(', '),
      nutrition: {
        basis: n.basis || 'per_100g',
        energy_kcal: n.energy_kcal ?? '',
        energy_kj: n.energy_kj ?? '',
        sugars_g: n.sugars_g ?? '',
        saturated_fat_g: n.saturated_fat_g ?? '',
        trans_fat_g: n.trans_fat_g ?? '',
        sodium_mg: n.sodium_mg ?? '',
        salt_g: n.salt_g ?? '',
        fibre_g: n.fibre_g ?? '',
        protein_g: n.protein_g ?? '',
      },
    });
    setEditOpen(true);
  }

  async function handleSaveEdit(e) {
    e.preventDefault();
    if (!scan || isGuest) return;
    setSavingEdit(true);
    setError('');
    const en = editForm.nutrition || {};
    try {
      const res = await apiClient.patch(`/scans/${scan.id}`, {
        product_name: editForm.product_name.trim() || scan.product_name,
        product_category: editForm.product_category,
        serving_size: editForm.serving_size.trim() || '100g',
        ingredients: splitIngredientsList(editForm.ingredients),
        nutrition: {
          basis: en.basis || 'per_100g',
          energy_kcal: toOptionalNum(en.energy_kcal),
          energy_kj: toOptionalNum(en.energy_kj),
          sugars_g: toOptionalNum(en.sugars_g),
          saturated_fat_g: toOptionalNum(en.saturated_fat_g),
          trans_fat_g: toOptionalNum(en.trans_fat_g),
          sodium_mg: toOptionalNum(en.sodium_mg),
          salt_g: toOptionalNum(en.salt_g),
          fibre_g: toOptionalNum(en.fibre_g),
          protein_g: toOptionalNum(en.protein_g),
        },
        reanalyze_health: true,
      });
      setScan(res.data);
      setEditOpen(false);
    } catch (err) {
      setError(extractApiError(err, 'Could not save edits.'));
    } finally {
      setSavingEdit(false);
    }
  }

  async function handleCheckClaims(extraClaim = '') {
    if (!scan || isGuest) return;
    const list = Array.from(
      new Set([...selectedClaims, ...(extraClaim.trim() ? [extraClaim.trim()] : [])])
    );
    if (!list.length) return;
    setCheckingClaims(true);
    try {
      const res = await apiClient.post(`/scans/${scan.id}/claims`, { claims: list });
      setClaimResults(res.data || []);
      if (extraClaim.trim()) setCustomClaim('');
    } catch (err) {
      setError(extractApiError(err, 'Could not check packaging claims.'));
    } finally {
      setCheckingClaims(false);
    }
  }

  async function handleRunAiExplain() {
    if (!scan?.unknown_ingredients?.length || isGuest) return;
    setAiStatus('running');
    setAiProgress('Explaining with Groq AI...');
    try {
      let cachedRows = null;
      try {
        const groqRes = await apiClient.post('/ingredients/explain-groq', {
          ingredients: scan.unknown_ingredients,
        });
        cachedRows = groqRes.data;
      } catch {
        // Explicit confirmation before downloading ~200MB browser AI model
        const proceed = window.confirm(
          'Cloud AI (Groq) is unavailable. Download a ~200 MB local AI model into your browser to explain these ingredients offline?'
        );
        if (!proceed) {
          setAiStatus('idle');
          setAiProgress('');
          return;
        }
        setAiProgress('Loading browser AI model...');
        const { explainUnknownIngredientsLocally } = await import('../services/localAi');
        const explained = await explainUnknownIngredientsLocally(
          scan.unknown_ingredients,
          (info) => {
            setAiProgress(`Downloading model (${info.progress || 0}%)...`);
          }
        );
        if (explained.length > 0) {
          const res = await apiClient.post('/ingredients/cache', explained);
          cachedRows = res.data;
        }
      }

      if (cachedRows?.length > 0) {
        const byNorm = Object.fromEntries(cachedRows.map((item) => [item.normalized_name, item]));
        setScan((prev) => ({
          ...prev,
          unknown_ingredients: [],
          ingredients: prev.ingredients.map((ing) => byNorm[ing.normalized_name] || ing),
        }));
      }
      setAiStatus('done');
    } catch (err) {
      setAiProgress('');
      setError(extractApiError(err, 'Ingredient explanation failed.'));
      setAiStatus('idle');
    }
  }

  async function handleAsk(qText) {
    const q = (qText || question).trim();
    if (!q || isGuest || !scan) return;
    setAsking(true);
    setQuestion('');
    setError('');
    try {
      const res = await apiClient.post(`/scans/${scan.id}/ask`, { question: q });
      setQaHistory((prev) => [...prev, { q, a: res.data.answer, source: res.data.source }]);
    } catch (err) {
      setError(extractApiError(err, 'Could not answer question right now.'));
    } finally {
      setAsking(false);
    }
  }

  if (loading) {
    return (
      <div className="mx-auto max-w-4xl px-4 py-8 space-y-4">
        <div className="skeleton h-10 w-64" />
        <div className="skeleton h-40 w-full" />
        <div className="skeleton h-48 w-full" />
      </div>
    );
  }

  if (error && !scan) {
    return (
      <div className="mx-auto max-w-4xl px-4 py-10 space-y-4">
        <div role="alert" className="rounded-2xl border border-[#FECACA] bg-[#FEF2F2] p-4 text-sm text-[#991B1B]">
          {error}
        </div>
        <Link to="/" className="inline-flex items-center gap-1.5 text-sm font-semibold text-[#0F7657]">
          <ArrowLeft className="h-4 w-4" aria-hidden="true" /> Back to Scanner
        </Link>
      </div>
    );
  }

  if (!scan) {
    return (
      <div className="mx-auto max-w-4xl px-4 py-10 space-y-3 text-center">
        <p className="font-bold text-[#151B16]">No preview scan available</p>
        <Link to="/" className="btn-primary inline-flex items-center px-5 text-sm">Scan a Product</Link>
      </div>
    );
  }

  const dietary = scan.dietary_analysis || {};
  const flags = dietary.dietary_flags || {};
  const chipList = [
    flags.vegetarian === true && { label: 'Vegetarian', ok: true },
    flags.vegetarian === false && { label: 'Non-Vegetarian', ok: false },
    flags.vegan === true && { label: 'Vegan', ok: true },
    flags.palm_oil_free === true && { label: 'Palm-Oil Free', ok: true },
    flags.palm_oil_free === false && { label: 'Contains Palm Oil', ok: false },
    flags.no_artificial_colours === false && { label: 'Artificial Colours', ok: false },
    dietary.contains_gelatin && { label: 'Contains Gelatin', ok: false },
  ].filter(Boolean);

  return (
    <div className="mx-auto max-w-4xl px-4 py-6 space-y-5">
      {/* Header */}
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="flex items-start gap-3.5 min-w-0">
          {scan.image_url && scan.image_url.startsWith('http') && (
            <img src={scan.image_url} alt={scan.product_name} className="h-16 w-16 shrink-0 rounded-2xl border border-[#E2E6DE] bg-white object-cover" />
          )}
          <div className="min-w-0">
            <Link to={isGuest ? '/' : '/history'} className="inline-flex items-center gap-1 text-xs font-semibold text-[#5A655D] hover:text-[#151B16]">
              <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
              {isGuest ? 'New Scan' : 'Scan History'}
            </Link>
            <h1 className="mt-0.5 text-xl sm:text-2xl font-extrabold tracking-tight text-[#151B16] truncate">
              {scan.product_name}
            </h1>
            <p className="text-xs text-[#5A655D] font-mono">
              Serving {scan.serving_size} · Confidence {scan.ocr_confidence}%
              {isGuest ? ' · Guest Preview (not saved)' : ''}
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={toggleSimpleView}
            aria-pressed={simpleView}
            className={`inline-flex items-center gap-1.5 rounded-xl border px-3 py-2 text-xs font-bold min-h-[38px] transition ${
              simpleView
                ? 'border-[#0F7657] bg-[#0F7657] text-white'
                : 'border-[#B7DFCE] bg-[#E8F5EF] text-[#0F7657] hover:bg-[#D5EDE2]'
            }`}
          >
            {simpleView ? (
              <Maximize2 className="h-3.5 w-3.5" aria-hidden="true" />
            ) : (
              <Minimize2 className="h-3.5 w-3.5" aria-hidden="true" />
            )}
            {simpleView ? 'Full Details' : 'Simple View'}
          </button>

          <button
            type="button"
            onClick={handleShareSummary}
            className="btn-secondary inline-flex items-center gap-1.5 px-3 text-xs min-h-[38px]"
          >
            <Share2 className="h-3.5 w-3.5" aria-hidden="true" />
            {shareMsg || 'Share'}
          </button>

          {!isGuest && user && (
            <>
              <button
                type="button"
                onClick={handleToggleFavorite}
                aria-label={scan.is_favorite ? 'Remove from favorites' : 'Save to favorites'}
                className={`inline-flex items-center gap-1.5 rounded-xl border px-3 py-2 text-xs font-semibold min-h-[38px] ${
                  scan.is_favorite
                    ? 'border-[#FDE68A] bg-[#FFFBEB] text-[#B45309]'
                    : 'border-[#D5DBD0] bg-white text-[#4A554D] hover:bg-[#EEF1EB]'
                }`}
              >
                <Star className={`h-3.5 w-3.5 ${scan.is_favorite ? 'fill-[#D97706]' : ''}`} aria-hidden="true" />
                {scan.is_favorite ? 'Saved' : 'Save'}
              </button>
              <button type="button" onClick={openEditModal} className="btn-secondary inline-flex items-center gap-1.5 px-3 text-xs min-h-[38px]">
                <Pencil className="h-3.5 w-3.5" aria-hidden="true" />
                Edit
              </button>
              <button type="button" disabled={reanalyzing} onClick={handleReanalyze} className="btn-secondary inline-flex items-center gap-1.5 px-3 text-xs min-h-[38px]">
                <RefreshCw className={`h-3.5 w-3.5 ${reanalyzing ? 'animate-spin' : ''}`} aria-hidden="true" />
                Re-analyze
              </button>
            </>
          )}
        </div>
      </div>

      {error && <div role="alert" className="rounded-xl border border-[#FECACA] bg-[#FEF2F2] p-3 text-xs text-[#991B1B]">{error}</div>}

      {scan.ocr_confidence > 0 && scan.ocr_confidence < 55 && (
        <div role="alert" className="flex items-start gap-2.5 rounded-2xl border border-[#FDE68A] bg-[#FFFBEB] p-3.5 text-sm text-[#92400E]">
          <AlertTriangle className="h-5 w-5 shrink-0 mt-0.5 text-[#B45309]" aria-hidden="true" />
          <p><strong>Low read confidence ({scan.ocr_confidence}%):</strong> Results may reflect imperfect OCR. Verify against the physical package.</p>
        </div>
      )}

      {chipList.length > 0 && (
        <div className="flex flex-wrap gap-2">
          {chipList.map((c) => (
            <span
              key={c.label}
              className={`inline-flex items-center gap-1 rounded-full border px-3 py-1 text-xs font-semibold ${
                c.ok ? 'bg-[#ECFDF3] border-[#BBF7D0] text-[#15803D]' : 'bg-[#FEF2F2] border-[#FECACA] text-[#B91C1C]'
              }`}
            >
              {c.ok ? <Check className="h-3 w-3" aria-hidden="true" /> : <X className="h-3 w-3" aria-hidden="true" />}
              {c.label}
            </span>
          ))}
        </div>
      )}

      {simpleView ? (
        <SimpleReportSummary scan={scan} onExpandFull={toggleSimpleView} />
      ) : (
        <>
          <ScoreBadge grade={scan.score_grade} score={scan.score_numeric} breakdown={scan.score_breakdown} offMeta={scan.off_meta} />

      <CustomHealthReportCard
        report={scan.health_report}
        familyVerdicts={scan.family_verdicts}
        onTogglePersonalized={!isGuest && user ? handleTogglePersonalized : undefined}
        toggling={reanalyzing}
      />

      <AllergenAlert allergens={scan.allergens} />

      {(dietary.hidden_sugar_count >= 2 || dietary.top_three_warnings?.length > 0) && (
        <section className="rounded-2xl border border-[#FDE68A] bg-[#FFFBEB] p-4 space-y-2 text-xs text-[#78350F]">
          <p className="font-bold text-sm text-[#92400E]">Ingredient Order &amp; Hidden Sugar Check</p>
          {dietary.top_three_warnings?.length > 0 && (
            <p>
              <strong>Top 3 ingredients flag:</strong>{' '}
              <span className="font-semibold">{dietary.top_three_warnings.join(', ')}</span> appear(s) near the start of the list (highest share by weight).
            </p>
          )}
          {dietary.hidden_sugar_count >= 2 && (
            <p>
              <strong>{dietary.hidden_sugar_count} sugar aliases found:</strong> {dietary.hidden_sugars.join(', ')}.
            </p>
          )}
        </section>
      )}

      {/* Front-of-Pack Claim Buster */}
      {!isGuest && user && (
        <section className="lab-card p-5 space-y-3">
          <div className="flex items-center gap-2">
            <BadgeCheck className="h-4.5 w-4.5 text-[#0F7657]" aria-hidden="true" />
            <div>
              <h2 className="text-base font-bold text-[#151B16]">Front-of-Pack Claim Buster</h2>
              <p className="text-xs text-[#5A655D]">Tap any claim printed on the front wrapper to fact-check it against actual ingredients.</p>
            </div>
          </div>

          <div className="flex flex-wrap gap-1.5">
            {CLAIM_PRESETS.map((claim) => {
              const active = selectedClaims.includes(claim);
              return (
                <button
                  key={claim}
                  type="button"
                  onClick={() =>
                    setSelectedClaims((prev) =>
                      prev.includes(claim) ? prev.filter((x) => x !== claim) : [...prev, claim]
                    )
                  }
                  className={`rounded-full border px-3 py-1 text-xs font-semibold transition ${
                    active ? 'bg-[#0F7657] text-white border-[#0F7657]' : 'bg-[#F6F7F4] text-[#313A33] border-[#D5DBD0] hover:border-[#0F7657]'
                  }`}
                >
                  {claim}
                </button>
              );
            })}
          </div>

          <div className="flex gap-2">
            <input
              type="text"
              value={customClaim}
              onChange={(e) => setCustomClaim(e.target.value)}
              placeholder="Or type another claim printed on the box..."
              className="input-lab flex-1 text-xs"
            />
            <button
              type="button"
              disabled={checkingClaims || (!selectedClaims.length && !customClaim.trim())}
              onClick={() => handleCheckClaims(customClaim)}
              className="btn-primary px-4 text-xs"
            >
              {checkingClaims ? 'Checking...' : 'Check Claims'}
            </button>
          </div>

          {claimResults.length > 0 && (
            <ul className="space-y-2 pt-1">
              {claimResults.map((res) => (
                <li key={res.claim} className={`rounded-xl border px-3.5 py-2.5 text-xs ${CLAIM_STYLE[res.status] || CLAIM_STYLE.caution}`}>
                  <span className="font-extrabold uppercase tracking-wide mr-2">{res.status}</span>
                  <strong className="mr-1.5">&ldquo;{res.claim}&rdquo;:</strong>
                  <span>{res.summary}</span>
                </li>
              ))}
            </ul>
          )}
        </section>
      )}

      <PortionCalculatorCard scan={scan} budget={scan.daily_budget} isGuest={isGuest} />

      {/* Higher-Scoring Alternatives */}
      {!isGuest && (loadingAlts || alternatives.length > 0) && (
        <section className="lab-card p-5 space-y-3">
          <div className="flex items-center gap-2">
            <ArrowRightLeft className="h-4.5 w-4.5 text-[#0F7657]" aria-hidden="true" />
            <h2 className="text-base font-bold text-[#151B16]">Higher-Scoring Alternatives</h2>
          </div>
          {loadingAlts ? (
            <div className="grid sm:grid-cols-2 gap-3">
              <div className="skeleton h-16" />
              <div className="skeleton h-16" />
            </div>
          ) : (
            <div className="grid sm:grid-cols-2 gap-3">
              {alternatives.map((alt) => (
                <div key={alt.barcode} className="rounded-xl border border-[#E2E6DE] bg-[#F6F7F4]/70 p-3 space-y-2 hover:border-[#0F7657] hover:bg-white transition">
                  <button type="button" onClick={() => navigate(`/?barcode=${alt.barcode}`)} className="w-full flex items-center gap-3 text-left">
                    {alt.image_url && <img src={alt.image_url} alt="" className="h-12 w-12 shrink-0 rounded-lg object-cover border border-[#E2E6DE] bg-white" />}
                    <div className="min-w-0 flex-1">
                      <p className="text-xs font-bold text-[#151B16] truncate">{alt.product_name}</p>
                      <p className="text-[11px] text-[#5A655D] font-mono">
                        {alt.sugars_100g != null ? `Sugar ${alt.sugars_100g}g` : ''}
                        {alt.protein_100g != null ? ` · Protein ${alt.protein_100g}g` : ''}
                      </p>
                    </div>
                    <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-[#15803D] text-xs font-extrabold text-white">
                      {alt.nutriscore_grade}
                    </span>
                  </button>
                  <ShoppingLinks links={alt.links} query={alt.product_name} />
                </div>
              ))}
            </div>
          )}
        </section>
      )}

      {/* Ask AI About This Product */}
      {!isGuest && user && (
        <section className="lab-card p-5 space-y-3">
          <div className="flex items-center gap-2">
            <Sparkles className="h-4.5 w-4.5 text-[#0F7657]" aria-hidden="true" />
            <h2 className="text-base font-bold text-[#151B16]">Ask About This Product</h2>
          </div>

          <div className="flex flex-wrap gap-1.5">
            {STARTER_QUESTIONS.map((q) => (
              <button
                key={q}
                type="button"
                disabled={asking}
                onClick={() => handleAsk(q)}
                className="rounded-full border border-[#D5DBD0] bg-[#F6F7F4] px-3 py-1 text-xs font-medium text-[#313A33] hover:bg-[#E8F5EF] hover:border-[#0F7657]"
              >
                {q}
              </button>
            ))}
          </div>

          {qaHistory.length > 0 && (
            <div className="space-y-2.5 pt-1">
              {qaHistory.map((item, idx) => (
                <div key={idx} className="rounded-xl border border-[#E2E6DE] bg-[#F6F7F4]/70 p-3 space-y-1.5 text-xs">
                  <p className="font-bold text-[#151B16]">{item.q}</p>
                  <p className="text-[#313A33] leading-relaxed">{item.a}</p>
                </div>
              ))}
            </div>
          )}

          <form onSubmit={(e) => { e.preventDefault(); handleAsk(); }} className="flex gap-2">
            <input type="text" value={question} onChange={(e) => setQuestion(e.target.value)} placeholder="Ask e.g. 'Is this okay for kids?' or 'How much sugar is in 2 pieces?'" className="input-lab flex-1" />
            <button type="submit" disabled={asking || !question.trim()} className="btn-primary px-4 inline-flex items-center gap-1.5 text-xs">
              {asking ? <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" /> : <Send className="h-4 w-4" aria-hidden="true" />}
              Ask
            </button>
          </form>
        </section>
      )}

      {/* Ingredients Breakdown */}
      <section className="space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-lg font-bold text-[#151B16]">Ingredients Breakdown ({scan.ingredients.length})</h2>
          {!isGuest && scan.unknown_ingredients.length > 0 && (
            <button
              type="button"
              disabled={aiStatus === 'running'}
              onClick={handleRunAiExplain}
              className="inline-flex items-center gap-1.5 rounded-xl bg-[#151B16] px-4 py-2 text-xs font-semibold text-white hover:bg-[#2A332C] disabled:opacity-60 min-h-[38px]"
            >
              {aiStatus === 'running' ? <Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden="true" /> : <Bot className="h-3.5 w-3.5" aria-hidden="true" />}
              {aiStatus === 'running' ? aiProgress : `Explain ${scan.unknown_ingredients.length} Unknown with AI`}
            </button>
          )}
        </div>

        {scan.ingredients.length === 0 ? (
          <p className="lab-card p-4 text-sm text-[#5A655D]">No individual ingredients were parsed from this label.</p>
        ) : (
          <div className="space-y-2.5">
            {scan.ingredients.map((item, idx) => (
              <IngredientCard key={`${item.normalized_name}-${idx}`} item={item} />
            ))}
          </div>
        )}
      </section>

      <details className="lab-card p-4 text-xs text-[#5A655D]">
        <summary className="cursor-pointer font-bold text-[#151B16]">Raw extracted label text</summary>
        <pre className="mt-2 whitespace-pre-wrap font-mono text-xs text-[#313A33]">{scan.raw_text}</pre>
      </details>
        </>
      )}

      {/* Full Edit Modal (Product + Ingredients + Nutrition Numbers) */}
      {editOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-[#151B16]/45 p-4 backdrop-blur-xs overflow-y-auto">
          <form onSubmit={handleSaveEdit} className="lab-card w-full max-w-xl p-6 space-y-4 my-auto">
            <div className="flex items-center justify-between">
              <h2 className="text-lg font-bold text-[#151B16]">Edit Scan &amp; Nutrition</h2>
              <button type="button" onClick={() => setEditOpen(false)} className="rounded-lg p-1.5 text-[#5A655D] hover:bg-[#EEF1EB]" aria-label="Close edit modal">
                <X className="h-4 w-4" aria-hidden="true" />
              </button>
            </div>

            <div>
              <label className="block text-xs font-bold text-[#151B16] mb-1">Product Name</label>
              <input type="text" value={editForm.product_name} onChange={(e) => setEditForm((f) => ({ ...f, product_name: e.target.value }))} className="input-lab" />
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-bold text-[#151B16] mb-1">Category</label>
                <select value={editForm.product_category} onChange={(e) => setEditForm((f) => ({ ...f, product_category: e.target.value }))} className="input-lab">
                  {PRODUCT_CATEGORIES.map((c) => <option key={c.value} value={c.value}>{c.label}</option>)}
                </select>
              </div>
              <div>
                <label className="block text-xs font-bold text-[#151B16] mb-1">Serving Size</label>
                <input type="text" value={editForm.serving_size} onChange={(e) => setEditForm((f) => ({ ...f, serving_size: e.target.value }))} className="input-lab font-mono" />
              </div>
            </div>

            <div>
              <label className="block text-xs font-bold text-[#151B16] mb-1">Ingredients</label>
              <textarea rows={3} value={editForm.ingredients} onChange={(e) => setEditForm((f) => ({ ...f, ingredients: e.target.value }))} className="input-lab text-xs" />
            </div>

            <div className="space-y-2">
              <div className="flex items-center justify-between">
                <span className="text-xs font-bold text-[#151B16]">Nutrition Values</span>
                <select
                  value={editForm.nutrition.basis}
                  onChange={(e) => setEditForm((f) => ({ ...f, nutrition: { ...f.nutrition, basis: e.target.value } }))}
                  className="rounded-lg border border-[#D5DBD0] px-2 py-1 text-xs font-semibold"
                >
                  <option value="per_100g">Per 100g / 100ml</option>
                  <option value="per_serving">Per Serving</option>
                </select>
              </div>
              <div className="grid grid-cols-3 gap-2">
                {[
                  ['energy_kcal', 'kcal'],
                  ['energy_kj', 'kJ'],
                  ['sugars_g', 'Sugars (g)'],
                  ['saturated_fat_g', 'Sat Fat (g)'],
                  ['trans_fat_g', 'Trans Fat (g)'],
                  ['sodium_mg', 'Sodium (mg)'],
                  ['salt_g', 'Salt (g)'],
                  ['fibre_g', 'Fibre (g)'],
                  ['protein_g', 'Protein (g)'],
                ].map(([key, label]) => (
                  <div key={key}>
                    <label className="block text-[10px] font-semibold text-[#5A655D] mb-0.5">{label}</label>
                    <input
                      type="number"
                      step="0.01"
                      min="0"
                      value={editForm.nutrition[key]}
                      onChange={(e) =>
                        setEditForm((f) => ({ ...f, nutrition: { ...f.nutrition, [key]: e.target.value } }))
                      }
                      className="input-lab font-mono text-xs min-h-[36px] py-1"
                    />
                  </div>
                ))}
              </div>
            </div>

            <div className="flex justify-end gap-2 pt-2">
              <button type="button" onClick={() => setEditOpen(false)} className="btn-secondary px-4 text-xs">Cancel</button>
              <button type="submit" disabled={savingEdit} className="btn-primary px-5 text-xs">
                {savingEdit ? 'Saving...' : 'Save & Re-score'}
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
