import { useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { apiClient, extractApiError } from '../api/client';

const METRICS = [
  { key: 'energy_kj', label: 'Energy (kJ / 100g)', prefer: 'low' },
  { key: 'sugars_g', label: 'Sugars (g / 100g)', prefer: 'low' },
  { key: 'saturated_fat_g', label: 'Saturated Fat (g / 100g)', prefer: 'low' },
  { key: 'trans_fat_g', label: 'Trans Fat (g / 100g)', prefer: 'low' },
  { key: 'salt_g', label: 'Salt (g / 100g)', prefer: 'low' },
  { key: 'fibre_g', label: 'Dietary Fibre (g / 100g)', prefer: 'high' },
  { key: 'protein_g', label: 'Protein (g / 100g)', prefer: 'high' },
];

const VERDICT_PILL = {
  Safe: 'bg-[#ECFDF3] text-[#15803D] border-[#BBF7D0]',
  Limit: 'bg-[#FFFBEB] text-[#B45309] border-[#FDE68A]',
  Avoid: 'bg-[#FEF2F2] text-[#B91C1C] border-[#FECACA]',
};

const GRADE_PILL = {
  A: 'bg-[#15803D] text-white',
  B: 'bg-[#4D7C0F] text-white',
  C: 'bg-[#B45309] text-white',
  D: 'bg-[#C2410C] text-white',
  E: 'bg-[#B91C1C] text-white',
  'N/A': 'bg-[#64748B] text-white',
};

function getBestWorst(values, prefer) {
  const nums = values.filter((v) => typeof v === 'number' && Number.isFinite(v));
  if (nums.length < 2) return { best: null, worst: null };
  const min = Math.min(...nums);
  const max = Math.max(...nums);
  if (min === max) return { best: null, worst: null };
  return prefer === 'high' ? { best: max, worst: min } : { best: min, worst: max };
}

export default function ComparePage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const idsParam = searchParams.get('ids') || '';
  const [allScans, setAllScans] = useState([]);
  const [products, setProducts] = useState([]);
  const [picks, setPicks] = useState(['', '', '']);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;
    apiClient
      .get('/scans?limit=100')
      .then((res) => {
        if (!active) return;
        const list = res.data || [];
        setAllScans(list);
        if (!idsParam && list.length >= 2) {
          setPicks([list[0].id, list[1].id, '']);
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
    const parts = idsParam.split(',').filter(Boolean).slice(0, 3);
    setPicks([parts[0] || '', parts[1] || '', parts[2] || '']);

    apiClient
      .get(`/scans/compare?ids=${encodeURIComponent(parts.join(','))}`)
      .then((res) => {
        if (active) setProducts(res.data.scans || []);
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
    const chosen = Array.from(new Set(picks.filter(Boolean)));
    if (chosen.length >= 2) {
      setSearchParams({ ids: chosen.join(',') });
    } else {
      setError('Select at least two different products to compare.');
    }
  }

  // Shared vs unique ingredient sets
  const ingSets = products.map(
    (p) => new Set((p.ingredients || []).map((i) => i.normalized_name))
  );
  const sharedIngs =
    products.length >= 2
      ? Array.from(ingSets[0]).filter((norm) => ingSets.every((s) => s.has(norm)))
      : [];

  return (
    <div className="mx-auto max-w-6xl px-4 py-6 sm:py-8 space-y-6">
      <div>
        <h1 className="text-2xl font-extrabold tracking-tight text-[#151B16]">Compare Products</h1>
        <p className="text-sm text-[#5A655D]">
          Compare 2 or 3 products side by side with nutrient winners, personalized verdicts, and shared ingredients.
        </p>
      </div>

      {allScans.length >= 2 && (
        <form onSubmit={handleCompareSubmit} className="lab-card p-4 grid gap-3 sm:grid-cols-4">
          {[0, 1, 2].map((idx) => (
            <select
              key={idx}
              aria-label={`Product ${idx + 1}`}
              value={picks[idx]}
              onChange={(e) => {
                const next = [...picks];
                next[idx] = e.target.value;
                setPicks(next);
              }}
              className="input-lab"
            >
              <option value="">{idx === 2 ? 'Optional 3rd product...' : `Select product ${idx + 1}...`}</option>
              {allScans.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.product_name} ({s.score_grade}{s.score_numeric != null ? ` · ${s.score_numeric}` : ''})
                </option>
              ))}
            </select>
          ))}
          <button type="submit" className="btn-primary px-4 text-sm">
            Compare
          </button>
        </form>
      )}

      {loading && (
        <div className="skeleton h-64 w-full" />
      )}

      {error && (
        <div role="alert" className="rounded-xl border border-[#FECACA] bg-[#FEF2F2] p-3 text-sm text-[#991B1B]">
          {error}
        </div>
      )}

      {!loading && allScans.length < 2 && (
        <div className="lab-card p-8 text-center text-sm text-[#5A655D] space-y-3">
          <p>Scan at least two products first to compare them side by side.</p>
          <Link to="/" className="btn-primary inline-flex items-center px-5 text-xs">
            Go to Scanner
          </Link>
        </div>
      )}

      {products.length >= 2 && !loading && (
        <div className="space-y-5">
          <div className="lab-card overflow-x-auto">
            <table className="w-full text-left text-sm min-w-[560px]">
              <thead className="border-b border-[#E2E6DE] bg-[#EEF1EB]">
                <tr>
                  <th className="p-4 text-xs font-bold uppercase tracking-wider text-[#5A655D]">Metric</th>
                  {products.map((p) => (
                    <th key={p.id} className="p-4 font-extrabold text-[#151B16]">
                      <Link to={`/results/${p.id}`} className="hover:text-[#0F7657]">
                        {p.product_name}
                      </Link>
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-[#E2E6DE]">
                <tr>
                  <td className="p-4 font-semibold text-[#5A655D]">Nutri-Score 2023</td>
                  {products.map((p) => (
                    <td key={p.id} className="p-4">
                      <span
                        className={`inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1 text-xs font-extrabold ${
                          GRADE_PILL[p.score_grade] || GRADE_PILL['N/A']
                        }`}
                      >
                        {p.score_grade}
                        {p.score_numeric != null && (
                          <span className="font-mono font-semibold opacity-90">{p.score_numeric}/100</span>
                        )}
                      </span>
                    </td>
                  ))}
                </tr>
                <tr>
                  <td className="p-4 font-semibold text-[#5A655D]">Your Verdict</td>
                  {products.map((p) => {
                    const v = p.health_report?.verdict || 'Limit';
                    return (
                      <td key={p.id} className="p-4">
                        <span className={`inline-flex rounded-full border px-2.5 py-0.5 text-xs font-bold uppercase ${VERDICT_PILL[v] || VERDICT_PILL.Limit}`}>
                          {v}
                        </span>
                      </td>
                    );
                  })}
                </tr>
                <tr>
                  <td className="p-4 font-semibold text-[#5A655D]">Processing (NOVA)</td>
                  {products.map((p) => (
                    <td key={p.id} className="p-4 font-mono text-xs text-[#313A33]">
                      {p.off_meta?.nova_group ? `NOVA ${p.off_meta.nova_group}` : '—'}
                    </td>
                  ))}
                </tr>
                {METRICS.map((m) => {
                  const vals = products.map((p) => p.score_breakdown?.per_100g?.[m.key]);
                  const { best, worst } = getBestWorst(vals, m.prefer);
                  return (
                    <tr key={m.key}>
                      <td className="p-4 text-[#5A655D]">{m.label}</td>
                      {products.map((p, idx) => {
                        const val = vals[idx];
                        const isBest = best !== null && val === best;
                        const isWorst = worst !== null && val === worst;
                        return (
                          <td
                            key={p.id}
                            className={`p-4 font-mono text-xs sm:text-sm tabular-nums ${
                              isBest
                                ? 'text-[#15803D] font-bold bg-[#ECFDF3]/50'
                                : isWorst
                                  ? 'text-[#B91C1C] font-semibold bg-[#FEF2F2]/40'
                                  : 'text-[#151B16]'
                            }`}
                          >
                            {val !== null && val !== undefined ? val : '—'}
                          </td>
                        );
                      })}
                    </tr>
                  );
                })}
                <tr>
                  <td className="p-4 text-[#5A655D]">Allergens &amp; Flags</td>
                  {products.map((p) => (
                    <td key={p.id} className="p-4 text-xs text-[#313A33]">
                      {p.allergens.length > 0
                        ? p.allergens.map((a) => `${a.allergen}${a.severity === 'may_contain' ? ' (traces)' : ''}`).join(', ')
                        : 'None matched'}
                    </td>
                  ))}
                </tr>
              </tbody>
            </table>
          </div>

          <section className="lab-card p-5 space-y-3">
            <h2 className="text-sm font-bold text-[#151B16]">
              Shared vs Unique Ingredients
            </h2>
            <p className="text-xs text-[#5A655D]">
              <strong>Shared ({sharedIngs.length}):</strong>{' '}
              {sharedIngs.length > 0 ? sharedIngs.join(', ') : 'No overlapping ingredients parsed.'}
            </p>
            <div className={`grid gap-3 ${products.length === 3 ? 'sm:grid-cols-3' : 'sm:grid-cols-2'}`}>
              {products.map((p) => {
                const unique = (p.ingredients || []).filter((i) => !sharedIngs.includes(i.normalized_name));
                return (
                  <div key={p.id} className="rounded-xl border border-[#E2E6DE] bg-[#F6F7F4]/60 p-3 text-xs">
                    <p className="font-bold text-[#151B16] mb-1">
                      Unique to {p.product_name} ({unique.length})
                    </p>
                    <p className="text-[#5A655D] leading-relaxed">
                      {unique.length > 0 ? unique.map((u) => u.raw_name).join(', ') : 'None'}
                    </p>
                  </div>
                );
              })}
            </div>
          </section>
        </div>
      )}
    </div>
  );
}
