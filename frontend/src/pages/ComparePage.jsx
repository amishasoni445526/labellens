import { useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { Loader2 } from 'lucide-react';
import { apiClient, extractApiError } from '../api/client';
import DisclaimerBanner from '../components/DisclaimerBanner';

const METRICS = [
  ['energy_kj', 'Energy (kJ / 100g)'],
  ['sugars_g', 'Sugars (g / 100g)'],
  ['saturated_fat_g', 'Saturated Fat (g / 100g)'],
  ['trans_fat_g', 'Trans Fat (g / 100g)'],
  ['salt_g', 'Salt (g / 100g)'],
  ['fibre_g', 'Dietary Fibre (g / 100g)'],
  ['protein_g', 'Protein (g / 100g)'],
];

export default function ComparePage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const idsParam = searchParams.get('ids') || '';
  const [allScans, setAllScans] = useState([]);
  const [pair, setPair] = useState([]);
  const [pickA, setPickA] = useState('');
  const [pickB, setPickB] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;
    apiClient
      .get('/scans')
      .then((res) => {
        if (!active) return;
        setAllScans(res.data);
        if (!idsParam && res.data.length >= 2) {
          setPickA(res.data[0].id);
          setPickB(res.data[1].id);
        }
      })
      .catch(() => {})
      .finally(() => {
        if (active && !idsParam) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [idsParam]);

  useEffect(() => {
    if (!idsParam) return;
    let active = true;
    setLoading(true);
    setError('');
    const [a, b] = idsParam.split(',');
    setPickA(a || '');
    setPickB(b || '');

    apiClient
      .get(`/scans/compare?ids=${encodeURIComponent(idsParam)}`)
      .then((res) => {
        if (active) setPair(res.data.scans || []);
      })
      .catch((err) => {
        if (active) setError(extractApiError(err, 'Could not compare those scans.'));
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [idsParam]);

  function handleCompareSubmit(e) {
    e.preventDefault();
    if (pickA && pickB && pickA !== pickB) {
      setSearchParams({ ids: `${pickA},${pickB}` });
    } else {
      setError('Please choose two different products to compare.');
    }
  }

  return (
    <div className="mx-auto max-w-4xl px-4 py-6 space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Compare Two Products</h1>
        <p className="text-sm text-slate-600">Side-by-side nutrition score, per-100g macros, and allergens.</p>
      </div>

      <DisclaimerBanner />

      {allScans.length >= 2 && (
        <form onSubmit={handleCompareSubmit} className="grid gap-3 sm:grid-cols-[1fr_1fr_auto] rounded-2xl border border-slate-200 bg-white p-4 shadow-xs">
          <select
            aria-label="First product"
            value={pickA}
            onChange={(e) => setPickA(e.target.value)}
            className="rounded-xl border border-slate-300 px-3 py-2 text-sm"
          >
            <option value="">Select product A...</option>
            {allScans.map((s) => (
              <option key={s.id} value={s.id}>
                {s.product_name} ({s.score_grade} · {s.score_numeric})
              </option>
            ))}
          </select>
          <select
            aria-label="Second product"
            value={pickB}
            onChange={(e) => setPickB(e.target.value)}
            className="rounded-xl border border-slate-300 px-3 py-2 text-sm"
          >
            <option value="">Select product B...</option>
            {allScans.map((s) => (
              <option key={s.id} value={s.id}>
                {s.product_name} ({s.score_grade} · {s.score_numeric})
              </option>
            ))}
          </select>
          <button
            type="submit"
            className="rounded-xl bg-emerald-600 px-4 py-2 text-sm font-semibold text-white hover:bg-emerald-700"
          >
            Compare
          </button>
        </form>
      )}

      {loading && (
        <div className="py-10 text-center">
          <Loader2 className="mx-auto h-7 w-7 animate-spin text-emerald-600" aria-hidden="true" />
        </div>
      )}

      {error && (
        <div role="alert" className="rounded-xl border border-rose-200 bg-rose-50 p-3 text-sm text-rose-800">
          {error}
        </div>
      )}

      {!loading && allScans.length < 2 && (
        <div className="rounded-2xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-600">
          Scan at least two products first so you can compare them here.{' '}
          <Link to="/" className="font-semibold text-emerald-700 underline">
            Go to Scanner
          </Link>
        </div>
      )}

      {pair.length === 2 && (
        <div className="overflow-x-auto rounded-2xl border border-slate-200 bg-white shadow-sm">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-200 bg-slate-50">
              <tr>
                <th className="p-4 font-semibold text-slate-600">Metric</th>
                {pair.map((p) => (
                  <th key={p.id} className="p-4 font-bold text-slate-900">
                    {p.product_name}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              <tr>
                <td className="p-4 font-medium text-slate-700">Nutrition Score</td>
                {pair.map((p) => (
                  <td key={p.id} className="p-4 font-bold text-slate-900">
                    Grade {p.score_grade} ({p.score_numeric} / 100)
                  </td>
                ))}
              </tr>
              {METRICS.map(([key, label]) => (
                <tr key={key}>
                  <td className="p-4 text-slate-600">{label}</td>
                  {pair.map((p) => {
                    const val = p.score_breakdown?.per_100g?.[key];
                    return (
                      <td key={p.id} className="p-4 font-mono text-xs sm:text-sm">
                        {val !== null && val !== undefined ? val : '—'}
                      </td>
                    );
                  })}
                </tr>
              ))}
              <tr>
                <td className="p-4 text-slate-600">Allergens</td>
                {pair.map((p) => (
                  <td key={p.id} className="p-4 text-xs">
                    {p.allergens.length > 0
                      ? p.allergens.map((a) => a.allergen).join(', ')
                      : 'None matched'}
                  </td>
                ))}
              </tr>
              <tr>
                <td className="p-4 text-slate-600">Ingredients Count</td>
                {pair.map((p) => (
                  <td key={p.id} className="p-4">{p.ingredients.length}</td>
                ))}
              </tr>
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
