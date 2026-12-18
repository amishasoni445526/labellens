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
} from 'lucide-react';
import { apiClient, extractApiError } from '../api/client';
import { useAuth } from '../api/AuthContext';
import { explainUnknownIngredientsLocally } from '../services/localAi';
import { splitIngredientsList } from '../services/labelParser';
import { PRODUCT_CATEGORIES } from '../constants/healthOptions';
import ScoreBadge from '../components/ScoreBadge';
import AllergenAlert from '../components/AllergenAlert';
import IngredientCard from '../components/IngredientCard';
import CustomHealthReportCard from '../components/CustomHealthReportCard';
import PortionCalculatorCard from '../components/PortionCalculatorCard';
import ShoppingLinks from '../components/ShoppingLinks';

const STARTER_QUESTIONS = [
  'Is this a good post-workout snack?',
  'Can I eat this with my health profile?',
  'What is the main concern in these ingredients?',
];

export default function ResultsPage() {
  const { id } = useParams();
  const location = useLocation();
  const navigate = useNavigate();
  const { user } = useAuth();
  const isGuest = id === 'guest-preview' || Boolean(location.state?.isGuest);

  const [scan, setScan] = useState(location.state?.scan || null);
  const [loading, setLoading] = useState(!location.state?.scan && !isGuest);
  const [error, setError] = useState('');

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
  });
  const [savingEdit, setSavingEdit] = useState(false);

  // Ask AI Q&A
  const [question, setQuestion] = useState('');
  const [qaHistory, setQaHistory] = useState([]);
  const [asking, setAsking] = useState(false);

  useEffect(() => {
    if (isGuest) {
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
  }, [id, isGuest]);

  useEffect(() => {
    if (!scan || isGuest || !user) return;
    if (scan.score_grade && ['A', 'B'].includes(scan.score_grade) && scan.health_report?.verdict === 'Safe') {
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
  }, [scan?.id, scan?.score_grade, scan?.health_report?.verdict, isGuest, user]);

  async function handleToggleFavorite() {
    if (!scan || isGuest) return;
    try {
      const res = await apiClient.patch(`/scans/${scan.id}`, {
        is_favorite: !scan.is_favorite,
      });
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
    setEditForm({
      product_name: scan.product_name || '',
      product_category: scan.product_category || 'general',
      serving_size: scan.serving_size || '100g',
      ingredients: (scan.ingredients || []).map((i) => i.raw_name).join(', '),
    });
    setEditOpen(true);
  }

  async function handleSaveEdit(e) {
    e.preventDefault();
    if (!scan || isGuest) return;
    setSavingEdit(true);
    setError('');
    try {
      const res = await apiClient.patch(`/scans/${scan.id}`, {
        product_name: editForm.product_name.trim() || scan.product_name,
        product_category: editForm.product_category,
        serving_size: editForm.serving_size.trim() || '100g',
        ingredients: splitIngredientsList(editForm.ingredients),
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
        setAiProgress('Loading browser AI model...');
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
        <Link to="/" className="btn-primary inline-flex items-center px-5 text-sm">
          Scan a Product
        </Link>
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
            <img
              src={scan.image_url}
              alt={scan.product_name}
              className="h-16 w-16 shrink-0 rounded-2xl border border-[#E2E6DE] bg-white object-cover"
            />
          )}
          <div className="min-w-0">
            <Link
              to={isGuest ? '/' : '/history'}
              className="inline-flex items-center gap-1 text-xs font-semibold text-[#5A655D] hover:text-[#151B16]"
            >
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

        {!isGuest && user && (
          <div className="flex flex-wrap items-center gap-2">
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
            <button
              type="button"
              onClick={openEditModal}
              className="btn-secondary inline-flex items-center gap-1.5 px-3 text-xs min-h-[38px]"
            >
              <Pencil className="h-3.5 w-3.5" aria-hidden="true" />
              Edit
            </button>
            <button
              type="button"
              disabled={reanalyzing}
              onClick={handleReanalyze}
              className="btn-secondary inline-flex items-center gap-1.5 px-3 text-xs min-h-[38px]"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${reanalyzing ? 'animate-spin' : ''}`} aria-hidden="true" />
              Re-analyze
            </button>
          </div>
        )}
      </div>

      {error && (
        <div role="alert" className="rounded-xl border border-[#FECACA] bg-[#FEF2F2] p-3 text-xs text-[#991B1B]">
          {error}
        </div>
      )}

      {scan.ocr_confidence > 0 && scan.ocr_confidence < 55 && (
        <div role="alert" className="flex items-start gap-2.5 rounded-2xl border border-[#FDE68A] bg-[#FFFBEB] p-3.5 text-sm text-[#92400E]">
          <AlertTriangle className="h-5 w-5 shrink-0 mt-0.5 text-[#B45309]" aria-hidden="true" />
          <p>
            <strong>Low read confidence ({scan.ocr_confidence}%):</strong> Results may reflect imperfect OCR. Verify against the physical package.
          </p>
        </div>
      )}

      {/* Dietary & processing quick badges */}
      {chipList.length > 0 && (
        <div className="flex flex-wrap gap-2">
          {chipList.map((c) => (
            <span
              key={c.label}
              className={`inline-flex items-center gap-1 rounded-full border px-3 py-1 text-xs font-semibold ${
                c.ok
                  ? 'bg-[#ECFDF3] border-[#BBF7D0] text-[#15803D]'
                  : 'bg-[#FEF2F2] border-[#FECACA] text-[#B91C1C]'
              }`}
            >
              {c.ok ? <Check className="h-3 w-3" aria-hidden="true" /> : <X className="h-3 w-3" aria-hidden="true" />}
              {c.label}
            </span>
          ))}
        </div>
      )}

      <ScoreBadge
        grade={scan.score_grade}
        score={scan.score_numeric}
        breakdown={scan.score_breakdown}
        offMeta={scan.off_meta}
      />

      <CustomHealthReportCard
        report={scan.health_report}
        familyVerdicts={scan.family_verdicts}
        onTogglePersonalized={!isGuest && user ? handleTogglePersonalized : undefined}
        toggling={reanalyzing}
      />

      <AllergenAlert allergens={scan.allergens} />

      {/* Hidden Sugar & Top-3 Dominance Alert */}
      {(dietary.hidden_sugar_count >= 2 || dietary.top_three_warnings?.length > 0) && (
        <section className="rounded-2xl border border-[#FDE68A] bg-[#FFFBEB] p-4 space-y-2 text-xs text-[#78350F]">
          <p className="font-bold text-sm text-[#92400E]">Ingredient Order &amp; Hidden Sugar Check</p>
          {dietary.top_three_warnings?.length > 0 && (
            <p>
              <strong>Top 3 ingredients flag:</strong>{' '}
              <span className="font-semibold">{dietary.top_three_warnings.join(', ')}</span> appear(s) near the start of the ingredient list (highest proportion by weight).
            </p>
          )}
          {dietary.hidden_sugar_count >= 2 && (
            <p>
              <strong>{dietary.hidden_sugar_count} sugar aliases found:</strong>{' '}
              {dietary.hidden_sugars.join(', ')}. Manufacturers often split sugars under multiple names.
            </p>
          )}
        </section>
      )}

      <PortionCalculatorCard scan={scan} budget={scan.daily_budget} isGuest={isGuest} />

      {/* Healthier Alternatives from Open Food Facts */}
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
                <div
                  key={alt.barcode}
                  className="rounded-xl border border-[#E2E6DE] bg-[#F6F7F4]/70 p-3 space-y-2 hover:border-[#0F7657] hover:bg-white transition"
                >
                  <button
                    type="button"
                    onClick={() => navigate(`/?barcode=${alt.barcode}`)}
                    className="w-full flex items-center gap-3 text-left"
                  >
                    {alt.image_url && (
                      <img
                        src={alt.image_url}
                        alt=""
                        className="h-12 w-12 shrink-0 rounded-lg object-cover border border-[#E2E6DE] bg-white"
                      />
                    )}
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

          <form
            onSubmit={(e) => {
              e.preventDefault();
              handleAsk();
            }}
            className="flex gap-2"
          >
            <input
              type="text"
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              placeholder="Ask e.g. 'Is this okay for kids?' or 'How much sugar is in 2 pieces?'"
              className="input-lab flex-1"
            />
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
          <h2 className="text-lg font-bold text-[#151B16]">
            Ingredients Breakdown ({scan.ingredients.length})
          </h2>

          {!isGuest && scan.unknown_ingredients.length > 0 && (
            <button
              type="button"
              disabled={aiStatus === 'running'}
              onClick={handleRunAiExplain}
              className="inline-flex items-center gap-1.5 rounded-xl bg-[#151B16] px-4 py-2 text-xs font-semibold text-white hover:bg-[#2A332C] disabled:opacity-60 min-h-[38px]"
            >
              {aiStatus === 'running' ? (
                <Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden="true" />
              ) : (
                <Bot className="h-3.5 w-3.5" aria-hidden="true" />
              )}
              {aiStatus === 'running'
                ? aiProgress
                : `Explain ${scan.unknown_ingredients.length} Unknown with AI`}
            </button>
          )}
        </div>

        {scan.ingredients.length === 0 ? (
          <p className="lab-card p-4 text-sm text-[#5A655D]">
            No individual ingredients were parsed from this label.
          </p>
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

      {/* Edit Modal */}
      {editOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-[#151B16]/45 p-4 backdrop-blur-xs">
          <form onSubmit={handleSaveEdit} className="lab-card w-full max-w-lg p-6 space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="text-lg font-bold text-[#151B16]">Edit Scan Details</h2>
              <button
                type="button"
                onClick={() => setEditOpen(false)}
                className="rounded-lg p-1.5 text-[#5A655D] hover:bg-[#EEF1EB]"
                aria-label="Close edit modal"
              >
                <X className="h-4 w-4" aria-hidden="true" />
              </button>
            </div>
            <div>
              <label className="block text-xs font-bold text-[#151B16] mb-1">Product Name</label>
              <input
                type="text"
                value={editForm.product_name}
                onChange={(e) => setEditForm((f) => ({ ...f, product_name: e.target.value }))}
                className="input-lab"
              />
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-bold text-[#151B16] mb-1">Category</label>
                <select
                  value={editForm.product_category}
                  onChange={(e) => setEditForm((f) => ({ ...f, product_category: e.target.value }))}
                  className="input-lab"
                >
                  {PRODUCT_CATEGORIES.map((c) => (
                    <option key={c.value} value={c.value}>{c.label}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-xs font-bold text-[#151B16] mb-1">Serving Size</label>
                <input
                  type="text"
                  value={editForm.serving_size}
                  onChange={(e) => setEditForm((f) => ({ ...f, serving_size: e.target.value }))}
                  className="input-lab font-mono"
                />
              </div>
            </div>
            <div>
              <label className="block text-xs font-bold text-[#151B16] mb-1">Ingredients</label>
              <textarea
                rows={4}
                value={editForm.ingredients}
                onChange={(e) => setEditForm((f) => ({ ...f, ingredients: e.target.value }))}
                className="input-lab"
              />
            </div>
            <div className="flex justify-end gap-2 pt-2">
              <button type="button" onClick={() => setEditOpen(false)} className="btn-secondary px-4 text-xs">
                Cancel
              </button>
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
