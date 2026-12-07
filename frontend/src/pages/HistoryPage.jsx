import { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { GitCompareArrows, Trash2, Loader2, ScanLine } from 'lucide-react';
import { apiClient, extractApiError } from '../api/client';

const GRADE_PILL = {
  A: 'bg-emerald-600 text-white',
  B: 'bg-lime-600 text-white',
  C: 'bg-amber-500 text-white',
  D: 'bg-orange-500 text-white',
  E: 'bg-rose-600 text-white',
};

export default function HistoryPage() {
  const [scans, setScans] = useState([]);
  const [selected, setSelected] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const navigate = useNavigate();

  useEffect(() => {
    let active = true;
    apiClient
      .get('/scans')
      .then((res) => {
        if (active) setScans(res.data);
      })
      .catch((err) => {
        if (active) setError(extractApiError(err, 'Failed to load scan history.'));
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  function toggleSelect(id) {
    setSelected((prev) => {
      if (prev.includes(id)) return prev.filter((x) => x !== id);
      if (prev.length >= 2) return [prev[1], id];
      return [...prev, id];
    });
  }

  async function handleDelete(id) {
    try {
      await apiClient.delete(`/scans/${id}`);
      setScans((prev) => prev.filter((s) => s.id !== id));
      setSelected((prev) => prev.filter((x) => x !== id));
    } catch (err) {
      setError(extractApiError(err, 'Could not delete scan.'));
    }
  }

  function goCompare() {
    if (selected.length === 2) {
      navigate(`/compare?ids=${selected[0]},${selected[1]}`);
    }
  }

  if (loading) {
    return (
      <div className="mx-auto max-w-4xl px-4 py-12 text-center text-slate-600">
        <Loader2 className="mx-auto h-7 w-7 animate-spin text-emerald-600" aria-hidden="true" />
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-4xl px-4 py-6 space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Scan History</h1>
          <p className="text-sm text-slate-600">Select any two products to compare side by side.</p>
        </div>
        <button
          type="button"
          disabled={selected.length !== 2}
          onClick={goCompare}
          className="inline-flex items-center gap-2 rounded-xl bg-emerald-600 px-4 py-2 text-sm font-semibold text-white hover:bg-emerald-700 disabled:opacity-40"
        >
          <GitCompareArrows className="h-4 w-4" aria-hidden="true" />
          Compare Selected ({selected.length}/2)
        </button>
      </div>

      {error && (
        <div role="alert" className="rounded-xl border border-rose-200 bg-rose-50 p-3 text-sm text-rose-800">
          {error}
        </div>
      )}

      {scans.length === 0 ? (
        <div className="rounded-2xl border border-slate-200 bg-white p-10 text-center">
          <ScanLine className="mx-auto h-8 w-8 text-slate-400" aria-hidden="true" />
          <p className="mt-2 font-semibold text-slate-800">No scans yet</p>
          <p className="mt-1 text-sm text-slate-500">Upload your first packaged food label to see its score.</p>
          <Link
            to="/"
            className="mt-4 inline-block rounded-xl bg-emerald-600 px-4 py-2 text-sm font-semibold text-white hover:bg-emerald-700"
          >
            Scan a Product
          </Link>
        </div>
      ) : (
        <ul className="space-y-3">
          {scans.map((scan) => {
            const isChecked = selected.includes(scan.id);
            return (
              <li
                key={scan.id}
                className={`flex items-center justify-between gap-3 rounded-2xl border bg-white p-4 shadow-xs transition ${
                  isChecked ? 'border-emerald-500 ring-2 ring-emerald-100' : 'border-slate-200'
                }`}
              >
                <div className="flex items-center gap-3 min-w-0">
                  <input
                    type="checkbox"
                    aria-label={`Select ${scan.product_name} for comparison`}
                    checked={isChecked}
                    onChange={() => toggleSelect(scan.id)}
                    className="h-4 w-4 rounded border-slate-300 text-emerald-600"
                  />
                  <span
                    className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-xl text-base font-extrabold ${
                      GRADE_PILL[scan.score_grade] || GRADE_PILL.C
                    }`}
                  >
                    {scan.score_grade}
                  </span>
                  <div className="min-w-0">
                    <Link
                      to={`/results/${scan.id}`}
                      className="block truncate font-semibold text-slate-900 hover:text-emerald-700"
                    >
                      {scan.product_name}
                    </Link>
                    <p className="text-xs text-slate-500">
                      Score {scan.score_numeric}/100 · {scan.allergens.length} allergen(s) ·{' '}
                      {new Date(scan.created_at).toLocaleDateString()}
                    </p>
                  </div>
                </div>

                <button
                  type="button"
                  onClick={() => handleDelete(scan.id)}
                  aria-label={`Delete ${scan.product_name}`}
                  className="rounded-lg p-2 text-slate-400 hover:bg-rose-50 hover:text-rose-600"
                >
                  <Trash2 className="h-4 w-4" aria-hidden="true" />
                </button>
              </li>
            );
          })}
        </ul>
      )}
    </div>
  );
}
