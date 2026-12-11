import { useEffect, useState } from 'react';
import { Link, useLocation, useParams } from 'react-router-dom';
import { ArrowLeft, Bot, Loader2, AlertTriangle } from 'lucide-react';
import { apiClient, extractApiError } from '../api/client';
import { explainUnknownIngredientsLocally } from '../services/localAi';
import DisclaimerBanner from '../components/DisclaimerBanner';
import ScoreBadge from '../components/ScoreBadge';
import AllergenAlert from '../components/AllergenAlert';
import IngredientCard from '../components/IngredientCard';
import CustomHealthReportCard from '../components/CustomHealthReportCard';

export default function ResultsPage() {
  const { id } = useParams();
  const location = useLocation();
  const [scan, setScan] = useState(location.state?.scan || null);
  const [loading, setLoading] = useState(!location.state?.scan);
  const [error, setError] = useState('');
  const [aiStatus, setAiStatus] = useState('idle'); // idle | running | done
  const [aiProgress, setAiProgress] = useState('');

  useEffect(() => {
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
  }, [id]);

  async function handleRunLocalAi() {
    if (!scan?.unknown_ingredients?.length) return;
    setAiStatus('running');
    setAiProgress('Explaining ingredients with Groq AI...');
    try {
      let cachedRows = null;
      try {
        const groqRes = await apiClient.post('/ingredients/explain-groq', {
          ingredients: scan.unknown_ingredients,
        });
        cachedRows = groqRes.data;
      } catch {
        // Fallback to browser Transformers.js if GROQ_API_KEY is unset or unavailable
        setAiProgress('Loading small local model in browser...');
        const explained = await explainUnknownIngredientsLocally(
          scan.unknown_ingredients,
          (info) => {
            setAiProgress(`Downloading browser model (${info.progress || 0}%)...`);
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

  if (loading) {
    return (
      <div className="mx-auto max-w-3xl px-4 py-12 text-center text-slate-600">
        <Loader2 className="mx-auto h-7 w-7 animate-spin text-emerald-600" aria-hidden="true" />
        <p className="mt-2 text-sm">Loading analysis...</p>
      </div>
    );
  }

  if (error || !scan) {
    return (
      <div className="mx-auto max-w-3xl px-4 py-10 space-y-4">
        <div role="alert" className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800">
          {error || 'Scan not found.'}
        </div>
        <Link to="/" className="inline-flex items-center gap-1.5 text-sm font-medium text-emerald-700">
          <ArrowLeft className="h-4 w-4" aria-hidden="true" /> Back to Scanner
        </Link>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-3xl px-4 py-6 space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <Link to="/history" className="inline-flex items-center gap-1 text-xs font-medium text-slate-500 hover:text-slate-800">
            <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" /> Scan History
          </Link>
          <h1 className="mt-1 text-2xl font-bold text-slate-900">{scan.product_name}</h1>
          <p className="text-xs text-slate-500">
            Serving size: {scan.serving_size} · OCR confidence: {scan.ocr_confidence}%
          </p>
        </div>
      </div>

      <DisclaimerBanner text={scan.disclaimer} />

      {scan.ocr_confidence > 0 && scan.ocr_confidence < 55 && (
        <div role="alert" className="flex items-start gap-2.5 rounded-xl border border-amber-300 bg-amber-50 p-3.5 text-sm text-amber-900">
          <AlertTriangle className="h-5 w-5 shrink-0 mt-0.5 text-amber-600" aria-hidden="true" />
          <p>
            <strong>Low OCR confidence ({scan.ocr_confidence}%):</strong> Results may reflect imperfect text extraction. Please double-check against the physical package.
          </p>
        </div>
      )}

      <ScoreBadge
        grade={scan.score_grade}
        score={scan.score_numeric}
        breakdown={scan.score_breakdown}
      />

      <CustomHealthReportCard report={scan.health_report} />

      <AllergenAlert allergens={scan.allergens} />

      <section className="space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-lg font-bold text-slate-900">
            Ingredients Breakdown ({scan.ingredients.length})
          </h2>

          {scan.unknown_ingredients.length > 0 && (
            <button
              type="button"
              disabled={aiStatus === 'running'}
              onClick={handleRunLocalAi}
              className="inline-flex items-center gap-1.5 rounded-xl bg-indigo-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-indigo-700 disabled:opacity-60"
            >
              {aiStatus === 'running' ? (
                <Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden="true" />
              ) : (
                <Bot className="h-3.5 w-3.5" aria-hidden="true" />
              )}
              {aiStatus === 'running'
                ? aiProgress || 'Running Browser AI...'
                : `Explain ${scan.unknown_ingredients.length} Unknown with Browser AI`}
            </button>
          )}
        </div>

        {scan.ingredients.length === 0 ? (
          <p className="rounded-xl border border-slate-200 bg-white p-4 text-sm text-slate-500">
            No individual ingredients were parsed from this label.
          </p>
        ) : (
          <div className="space-y-3">
            {scan.ingredients.map((item, idx) => (
              <IngredientCard key={`${item.normalized_name}-${idx}`} item={item} />
            ))}
          </div>
        )}
      </section>

      <details className="rounded-xl border border-slate-200 bg-white p-4 text-xs text-slate-600">
        <summary className="cursor-pointer font-semibold text-slate-800">Raw extracted OCR text</summary>
        <pre className="mt-2 whitespace-pre-wrap font-mono text-xs text-slate-700">{scan.raw_text}</pre>
      </details>
    </div>
  );
}
