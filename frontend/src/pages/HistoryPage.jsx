import { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  GitCompareArrows,
  Trash2,
  ScanLine,
  Star,
  Search,
  Download,
  ShoppingBasket,
} from 'lucide-react';
import { apiClient, extractApiError } from '../api/client';

const GRADE_PILL = {
  A: 'bg-[#15803D] text-white',
  B: 'bg-[#4D7C0F] text-white',
  C: 'bg-[#B45309] text-white',
  D: 'bg-[#C2410C] text-white',
  E: 'bg-[#B91C1C] text-white',
  'N/A': 'bg-[#64748B] text-white',
};

const VERDICT_PILL = {
  Safe: 'bg-[#ECFDF3] text-[#15803D] border-[#BBF7D0]',
  Limit: 'bg-[#FFFBEB] text-[#B45309] border-[#FDE68A]',
  Avoid: 'bg-[#FEF2F2] text-[#B91C1C] border-[#FECACA]',
};

export default function HistoryPage() {
  const [scans, setScans] = useState([]);
  const [selected, setSelected] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const [query, setQuery] = useState('');
  const [debouncedQuery, setDebouncedQuery] = useState('');
  const [gradeFilter, setGradeFilter] = useState('');
  const [verdictFilter, setVerdictFilter] = useState('');
  const [favOnly, setFavOnly] = useState(false);

  const navigate = useNavigate();

  // 250ms debounce to avoid hammering API per keystroke
  useEffect(() => {
    const timer = setTimeout(() => setDebouncedQuery(query.trim()), 250);
    return () => clearTimeout(timer);
  }, [query]);

  useEffect(() => {
    const controller = new AbortController();
    const params = new URLSearchParams();
    if (debouncedQuery) params.set('q', debouncedQuery);
    if (gradeFilter) params.set('grade', gradeFilter);
    if (verdictFilter) params.set('verdict', verdictFilter);
    if (favOnly) params.set('favorites_only', 'true');

    setLoading(true);
    apiClient
      .get(`/scans?${params.toString()}`, { signal: controller.signal })
      .then((res) => {
        setScans(res.data || []);
        setError('');
      })
      .catch((err) => {
        if (err?.code === 'ERR_CANCELED' || err?.name === 'CanceledError') return;
        setError(extractApiError(err, 'Failed to load scan history.'));
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false);
      });

    return () => controller.abort();
  }, [debouncedQuery, gradeFilter, verdictFilter, favOnly]);

  function toggleSelect(id) {
    setSelected((prev) => {
      if (prev.includes(id)) return prev.filter((x) => x !== id);
      if (prev.length >= 3) return [...prev.slice(1), id];
      return [...prev, id];
    });
  }

  async function handleToggleFavorite(scan) {
    try {
      const res = await apiClient.patch(`/scans/${scan.id}`, { is_favorite: !scan.is_favorite });
      setScans((prev) =>
        prev.map((s) => (s.id === scan.id ? { ...s, is_favorite: res.data.is_favorite } : s))
      );
    } catch (err) {
      setError(extractApiError(err, 'Could not update favorite.'));
    }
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

  function showSafeGroceryList() {
    setFavOnly(true);
    setVerdictFilter('Safe');
    setGradeFilter('');
  }

  function goCompare() {
    if (selected.length >= 2) {
      navigate(`/compare?ids=${selected.join(',')}`);
    }
  }

  return (
    <div className="mx-auto max-w-5xl px-4 py-6 sm:py-8 space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-extrabold tracking-tight text-[#151B16]">Scan History</h1>
          <p className="text-sm text-[#5A655D]">
            Search, favorite your safe staples, or select 2–3 products to compare.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={showSafeGroceryList}
            className="btn-secondary inline-flex items-center gap-1.5 px-3.5 text-xs min-h-[40px]"
          >
            <ShoppingBasket className="h-3.5 w-3.5 text-[#0F7657]" aria-hidden="true" />
            Safe Staples
          </button>
          <a
            href="/api/scans/export/csv"
            className="btn-secondary inline-flex items-center gap-1.5 px-3.5 text-xs min-h-[40px]"
          >
            <Download className="h-3.5 w-3.5" aria-hidden="true" />
            Export CSV
          </a>
          <button
            type="button"
            disabled={selected.length < 2}
            onClick={goCompare}
            className="btn-primary inline-flex items-center gap-2 px-4 text-xs min-h-[40px]"
          >
            <GitCompareArrows className="h-4 w-4" aria-hidden="true" />
            Compare ({selected.length}/3)
          </button>
        </div>
      </div>

      {/* Filter Bar */}
      <section className="lab-card p-4 flex flex-wrap items-center gap-2.5">
        <div className="relative flex-1 min-w-[180px]">
          <Search className="pointer-events-none h-4 w-4 text-[#8A948C] absolute left-3 top-1/2 -translate-y-1/2" aria-hidden="true" />
          <input
            type="search"
            aria-label="Search scans"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search product or ingredient..."
            className="input-lab pl-9"
          />
        </div>

        <select
          aria-label="Filter by grade"
          value={gradeFilter}
          onChange={(e) => setGradeFilter(e.target.value)}
          className="input-lab w-auto min-w-[115px]"
        >
          <option value="">All Grades</option>
          {['A', 'B', 'C', 'D', 'E', 'N/A'].map((g) => (
            <option key={g} value={g}>Grade {g}</option>
          ))}
        </select>

        <select
          aria-label="Filter by verdict"
          value={verdictFilter}
          onChange={(e) => setVerdictFilter(e.target.value)}
          className="input-lab w-auto min-w-[125px]"
        >
          <option value="">All Verdicts</option>
          <option value="Safe">Safe</option>
          <option value="Limit">Limit</option>
          <option value="Avoid">Avoid</option>
        </select>

        <button
          type="button"
          onClick={() => setFavOnly((v) => !v)}
          className={`inline-flex items-center gap-1.5 rounded-xl border px-3.5 text-xs font-semibold min-h-[42px] ${
            favOnly
              ? 'border-[#FDE68A] bg-[#FFFBEB] text-[#B45309]'
              : 'border-[#D5DBD0] bg-white text-[#4A554D] hover:bg-[#EEF1EB]'
          }`}
        >
          <Star className={`h-3.5 w-3.5 ${favOnly ? 'fill-[#D97706]' : ''}`} aria-hidden="true" />
          Favorites
        </button>
      </section>

      {error && (
        <div role="alert" className="rounded-xl border border-[#FECACA] bg-[#FEF2F2] p-3 text-sm text-[#991B1B]">
          {error}
        </div>
      )}

      {loading ? (
        <div className="space-y-3">
          <div className="skeleton h-20" />
          <div className="skeleton h-20" />
          <div className="skeleton h-20" />
        </div>
      ) : scans.length === 0 ? (
        <div className="lab-card p-10 text-center space-y-3">
          <ScanLine className="mx-auto h-8 w-8 text-[#8A948C]" aria-hidden="true" />
          <p className="font-bold text-[#151B16]">No matching scans</p>
          <p className="text-xs text-[#5A655D]">
            {query || gradeFilter || verdictFilter || favOnly
              ? 'Try clearing your filters to see all saved scans.'
              : 'Scan your first packaged food label to start building your history.'}
          </p>
          <Link to="/" className="btn-primary inline-flex items-center px-5 text-xs">
            Scan a Product
          </Link>
        </div>
      ) : (
        <ul className="space-y-2.5">
          {scans.map((scan) => {
            const isChecked = selected.includes(scan.id);
            return (
              <li
                key={scan.id}
                className={`lab-card flex items-center justify-between gap-3 p-4 transition ${
                  isChecked ? 'border-[#0F7657] ring-2 ring-[#0F7657]/15' : ''
                }`}
              >
                <div className="flex items-center gap-3 min-w-0">
                  <input
                    type="checkbox"
                    aria-label={`Select ${scan.product_name} for comparison`}
                    checked={isChecked}
                    onChange={() => toggleSelect(scan.id)}
                    className="h-4.5 w-4.5 rounded border-[#CBD2C6] accent-[#0F7657] cursor-pointer"
                  />
                  <span
                    className={`flex h-11 w-11 shrink-0 items-center justify-center rounded-xl text-sm font-extrabold ${
                      GRADE_PILL[scan.score_grade] || GRADE_PILL['N/A']
                    }`}
                  >
                    {scan.score_grade}
                  </span>
                  <div className="min-w-0">
                    <div className="flex flex-wrap items-center gap-2">
                      <Link
                        to={`/results/${scan.id}`}
                        className="truncate font-bold text-[#151B16] hover:text-[#0F7657] text-sm sm:text-[15px]"
                      >
                        {scan.product_name}
                      </Link>
                      {scan.verdict && (
                        <span className={`rounded-full border px-2 py-0.5 text-[10px] font-bold uppercase ${VERDICT_PILL[scan.verdict] || VERDICT_PILL.Limit}`}>
                          {scan.verdict}
                        </span>
                      )}
                      {scan.nova_group && (
                        <span className="rounded-full bg-[#EEF1EB] px-2 py-0.5 font-mono text-[10px] font-semibold text-[#5A655D]">
                          NOVA {scan.nova_group}
                        </span>
                      )}
                    </div>
                    <p className="mt-0.5 text-xs text-[#5A655D] font-mono tabular-nums">
                      {scan.score_numeric != null ? `${scan.score_numeric}/100` : 'No nutrition'} ·{' '}
                      {scan.allergens.length} flag(s) · {new Date(scan.created_at).toLocaleDateString()}
                    </p>
                  </div>
                </div>

                <div className="flex items-center gap-1">
                  <button
                    type="button"
                    onClick={() => handleToggleFavorite(scan)}
                    aria-label={scan.is_favorite ? `Unfavorite ${scan.product_name}` : `Favorite ${scan.product_name}`}
                    className="rounded-xl p-2 text-[#8A948C] hover:bg-[#FFFBEB] hover:text-[#D97706]"
                  >
                    <Star className={`h-4 w-4 ${scan.is_favorite ? 'fill-[#D97706] text-[#D97706]' : ''}`} aria-hidden="true" />
                  </button>
                  <button
                    type="button"
                    onClick={() => handleDelete(scan.id)}
                    aria-label={`Delete ${scan.product_name}`}
                    className="rounded-xl p-2 text-[#8A948C] hover:bg-[#FEF2F2] hover:text-[#B91C1C]"
                  >
                    <Trash2 className="h-4 w-4" aria-hidden="true" />
                  </button>
                </div>
              </li>
            );
          })}
        </ul>
      )}
    </div>
  );
}
