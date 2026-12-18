import { useState } from 'react';
import { Scale, PlusCircle, Check, IndianRupee } from 'lucide-react';
import { apiClient, extractApiError } from '../api/client';
import { localTodayIso } from '../utils/dateAndScore';

function parseServingGrams(servingSize) {
  if (!servingSize) return 30;
  const match = servingSize.match(/(\d+(?:\.\d+)?)\s*(g|gm|grams|ml)\b/i);
  if (match) {
    const n = Number(match[1]);
    if (Number.isFinite(n) && n > 0 && n <= 500) return Math.round(n);
  }
  return 30;
}

export default function PortionCalculatorCard({
  scan,
  budget = {},
  isGuest = false,
  onLogged,
}) {
  const defaultServing = parseServingGrams(scan?.serving_size);
  const [grams, setGrams] = useState(defaultServing);
  const [packPrice, setPackPrice] = useState('');
  const [packWeight, setPackWeight] = useState('');
  const [logging, setLogging] = useState(false);
  const [loggedMsg, setLoggedMsg] = useState('');
  const [error, setError] = useState('');

  const per100 = scan?.score_breakdown?.per_100g || {};
  const hasAny = Object.values(per100).some((v) => v !== null && v !== undefined);
  if (!hasAny) return null;

  const ratio = grams / 100;
  const kcal = per100.energy_kj != null ? (per100.energy_kj / 4.184) * ratio : null;
  const protein = per100.protein_g != null ? per100.protein_g * ratio : null;
  const sugars = per100.sugars_g != null ? per100.sugars_g * ratio : null;
  const satFat = per100.saturated_fat_g != null ? per100.saturated_fat_g * ratio : null;
  const sodium = per100.salt_g != null ? per100.salt_g * 400 * ratio : null;
  const fibre = per100.fibre_g != null ? per100.fibre_g * ratio : null;
  const teaspoons = sugars != null ? sugars / 4 : null;

  // Value / Price-per-Protein calculator
  const priceNum = Number(packPrice);
  const weightNum = Number(packWeight);
  const validPack = Number.isFinite(priceNum) && priceNum > 0 && Number.isFinite(weightNum) && weightNum > 0;
  const packRatio = validPack ? weightNum / 100 : null;
  const packProtein = validPack && per100.protein_g != null ? per100.protein_g * packRatio : null;
  const packKcal = validPack && per100.energy_kj != null ? (per100.energy_kj / 4.184) * packRatio : null;
  const packSugarTsp = validPack && per100.sugars_g != null ? (per100.sugars_g * packRatio) / 4 : null;
  const rsPer10gProt = packProtein && packProtein > 0 ? (priceNum / packProtein) * 10 : null;
  const rsPer100Kcal = packKcal && packKcal > 0 ? (priceNum / packKcal) * 100 : null;

  const presets = Array.from(new Set([defaultServing, 25, 50, 100])).sort((a, b) => a - b);

  const metrics = [
    { label: 'Calories', val: kcal, unit: 'kcal', target: budget.calories_kcal || 2000, goodHigh: false },
    { label: 'Protein', val: protein, unit: 'g', target: budget.protein_g || 70, goodHigh: true },
    { label: 'Sugars', val: sugars, unit: 'g', target: budget.sugars_g || 35, goodHigh: false, extra: teaspoons != null ? `≈ ${teaspoons.toFixed(1)} tsp` : '' },
    { label: 'Sodium', val: sodium, unit: 'mg', target: budget.sodium_mg || 2300, goodHigh: false },
    { label: 'Sat. Fat', val: satFat, unit: 'g', target: budget.sat_fat_g || 20, goodHigh: false },
    { label: 'Fibre', val: fibre, unit: 'g', target: budget.fibre_g || 28, goodHigh: true },
  ];

  async function handleLogToday() {
    setLogging(true);
    setError('');
    setLoggedMsg('');
    try {
      await apiClient.post('/log', {
        scan_id: scan.id,
        product_name: scan.product_name,
        day_key: localTodayIso(),
        grams,
      });
      setLoggedMsg(`Logged ${grams}g to today's intake (${localTodayIso()}).`);
      if (typeof onLogged === 'function') onLogged();
    } catch (err) {
      setError(extractApiError(err, 'Could not log serving.'));
    } finally {
      setLogging(false);
    }
  }

  return (
    <section className="lab-card p-5 sm:p-6 space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          <span className="flex h-8 w-8 items-center justify-center rounded-xl bg-[#E8F5EF] text-[#0F7657]">
            <Scale className="h-4 w-4" aria-hidden="true" />
          </span>
          <div>
            <h2 className="text-base font-bold text-[#151B16]">Portion &amp; Daily Budget Calculator</h2>
            <p className="text-xs text-[#5A655D]">Slide how much you eat to see exact macros &amp; daily share</p>
          </div>
        </div>
        <span className="rounded-xl bg-[#EEF1EB] px-3 py-1.5 font-mono text-sm font-bold text-[#151B16] tabular-nums">
          {grams} g
        </span>
      </div>

      <div className="space-y-2.5">
        <input
          type="range"
          min="10"
          max="250"
          step="5"
          value={grams}
          aria-label="Portion weight in grams"
          onChange={(e) => {
            setGrams(Number(e.target.value));
            setLoggedMsg('');
          }}
          className="w-full accent-[#0F7657] cursor-pointer"
        />
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex flex-wrap gap-1.5">
            {presets.map((p) => (
              <button
                key={p}
                type="button"
                onClick={() => {
                  setGrams(p);
                  setLoggedMsg('');
                }}
                className={`rounded-full px-3 py-1 text-xs font-semibold font-mono tabular-nums border transition ${
                  grams === p
                    ? 'bg-[#0F7657] text-white border-[#0F7657]'
                    : 'bg-white text-[#4A554D] border-[#D5DBD0] hover:bg-[#EEF1EB]'
                }`}
              >
                {p === defaultServing ? `Serve (${p}g)` : `${p}g`}
              </button>
            ))}
          </div>

          {!isGuest && scan.id !== 'guest-preview' && (
            <button
              type="button"
              onClick={handleLogToday}
              disabled={logging}
              className="btn-primary inline-flex items-center gap-1.5 px-3.5 text-xs min-h-[36px]"
            >
              {loggedMsg ? <Check className="h-3.5 w-3.5" aria-hidden="true" /> : <PlusCircle className="h-3.5 w-3.5" aria-hidden="true" />}
              {logging ? 'Logging...' : loggedMsg ? 'Logged' : `Log ${grams}g Today`}
            </button>
          )}
        </div>
      </div>

      {error && <p className="text-xs text-[#B91C1C]">{error}</p>}
      {loggedMsg && <p className="text-xs font-semibold text-[#15803D]">{loggedMsg}</p>}

      <div className="grid grid-cols-2 sm:grid-cols-3 gap-3 pt-1">
        {metrics.map((m) => {
          const pct = m.val != null && m.target > 0 ? Math.min(100, Math.round((m.val / m.target) * 100)) : 0;
          const barColor = m.goodHigh
            ? 'bg-[#0F7657]'
            : pct >= 50
              ? 'bg-[#B91C1C]'
              : pct >= 25
                ? 'bg-[#D97706]'
                : 'bg-[#0F7657]';
          return (
            <div key={m.label} className="rounded-xl border border-[#E2E6DE] bg-[#F6F7F4]/70 p-3">
              <div className="flex items-baseline justify-between gap-1">
                <span className="text-[11px] font-semibold text-[#5A655D]">{m.label}</span>
                {m.val != null && (
                  <span className="font-mono text-[10px] font-semibold text-[#5A655D] tabular-nums">
                    {pct}%
                  </span>
                )}
              </div>
              <p className="mt-1 font-mono text-base font-bold text-[#151B16] tabular-nums">
                {m.val != null ? (m.unit === 'kcal' || m.unit === 'mg' ? Math.round(m.val) : m.val.toFixed(1)) : '—'}{' '}
                <span className="text-[11px] font-medium text-[#5A655D]">{m.val != null ? m.unit : ''}</span>
              </p>
              {m.extra && <p className="text-[10px] font-semibold text-[#B45309] mt-0.5">{m.extra}</p>}
              <div className="mt-2 h-1.5 w-full rounded-full bg-[#E2E6DE] overflow-hidden">
                <div className={`h-full rounded-full transition-all ${barColor}`} style={{ width: `${m.val != null ? pct : 0}%` }} />
              </div>
            </div>
          );
        })}
      </div>

      {/* Optional Price-per-Protein & Whole-Pack Sugar */}
      <details className="border-t border-[#E2E6DE] pt-3 text-xs text-[#5A655D]">
        <summary className="cursor-pointer font-semibold text-[#151B16] inline-flex items-center gap-1.5">
          <IndianRupee className="h-3.5 w-3.5 text-[#0F7657]" aria-hidden="true" />
          Price-per-protein &amp; whole-pack sugar check (optional)
        </summary>
        <div className="mt-3 grid grid-cols-2 sm:grid-cols-4 gap-3 items-end">
          <div>
            <label className="block text-[10px] font-bold uppercase text-[#5A655D] mb-1">Pack Price (₹)</label>
            <input
              type="number"
              min="1"
              placeholder="e.g. 40"
              value={packPrice}
              onChange={(e) => setPackPrice(e.target.value)}
              className="input-lab font-mono text-xs min-h-[36px]"
            />
          </div>
          <div>
            <label className="block text-[10px] font-bold uppercase text-[#5A655D] mb-1">Pack Weight (g/ml)</label>
            <input
              type="number"
              min="1"
              placeholder="e.g. 120"
              value={packWeight}
              onChange={(e) => setPackWeight(e.target.value)}
              className="input-lab font-mono text-xs min-h-[36px]"
            />
          </div>
          {validPack && (
            <>
              <div className="rounded-xl border border-[#E2E6DE] bg-[#F6F7F4] p-2.5 text-center">
                <p className="text-[10px] font-bold text-[#5A655D]">Cost / 10g Protein</p>
                <p className="font-mono text-sm font-extrabold text-[#151B16]">
                  {rsPer10gProt != null ? `₹${rsPer10gProt.toFixed(1)}` : '—'}
                </p>
                {rsPer100Kcal != null && (
                  <p className="text-[10px] text-[#5A655D]">₹{rsPer100Kcal.toFixed(1)} / 100 kcal</p>
                )}
              </div>
              <div className="rounded-xl border border-[#FDE68A] bg-[#FFFBEB] p-2.5 text-center">
                <p className="text-[10px] font-bold text-[#92400E]">Whole-Pack Sugar</p>
                <p className="font-mono text-sm font-extrabold text-[#92400E]">
                  {packSugarTsp != null ? `${packSugarTsp.toFixed(1)} tsp` : '—'}
                </p>
              </div>
            </>
          )}
        </div>
      </details>
    </section>
  );
}
