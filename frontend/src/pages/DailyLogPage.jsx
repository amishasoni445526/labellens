import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Trash2, Plus, Calendar, Flame, ScanLine, TrendingUp } from 'lucide-react';
import { apiClient, extractApiError } from '../api/client';
import { localTodayIso } from '../utils/dateAndScore';

const BUDGET_CARDS = [
  { key: 'calories_kcal', label: 'Calories', unit: 'kcal', goodHigh: false },
  { key: 'protein_g', label: 'Protein', unit: 'g', goodHigh: true },
  { key: 'sugars_g', label: 'Sugars', unit: 'g', goodHigh: false },
  { key: 'sodium_mg', label: 'Sodium', unit: 'mg', goodHigh: false },
  { key: 'sat_fat_g', label: 'Sat. Fat', unit: 'g', goodHigh: false },
  { key: 'fibre_g', label: 'Fibre', unit: 'g', goodHigh: true },
];

export default function DailyLogPage() {
  const [day, setDay] = useState(localTodayIso());
  const [data, setData] = useState({ entries: [], totals: {}, budget: {} });
  const [weekly, setWeekly] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const [showAdd, setShowAdd] = useState(false);
  const [form, setForm] = useState({
    product_name: '',
    grams: '100',
    calories_kcal: '',
    protein_g: '',
    sugars_g: '',
    sodium_mg: '',
  });
  const [saving, setSaving] = useState(false);

  async function loadLog(targetDay) {
    setLoading(true);
    setError('');
    try {
      const [dayRes, weekRes] = await Promise.all([
        apiClient.get(`/log?day=${targetDay}`),
        apiClient.get(`/log/summary/weekly?end_day=${targetDay}`).catch(() => ({ data: null })),
      ]);
      setData(dayRes.data);
      setWeekly(weekRes.data);
    } catch (err) {
      setError(extractApiError(err, 'Could not load daily log.'));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadLog(day);
  }, [day]);

  async function handleAddManual(e) {
    e.preventDefault();
    if (!form.product_name.trim()) return;
    setSaving(true);
    setError('');
    try {
      await apiClient.post('/log', {
        product_name: form.product_name.trim(),
        day_key: day,
        grams: Number(form.grams) || 100,
        calories_kcal: form.calories_kcal ? Number(form.calories_kcal) : 0,
        protein_g: form.protein_g ? Number(form.protein_g) : 0,
        sugars_g: form.sugars_g ? Number(form.sugars_g) : 0,
        sodium_mg: form.sodium_mg ? Number(form.sodium_mg) : 0,
      });
      setForm({ product_name: '', grams: '100', calories_kcal: '', protein_g: '', sugars_g: '', sodium_mg: '' });
      setShowAdd(false);
      loadLog(day);
    } catch (err) {
      setError(extractApiError(err, 'Could not add entry.'));
    } finally {
      setSaving(false);
    }
  }

  async function handleDelete(id) {
    try {
      await apiClient.delete(`/log/${id}`);
      loadLog(day);
    } catch (err) {
      setError(extractApiError(err, 'Could not delete entry.'));
    }
  }

  const maxWeekCal = weekly
    ? Math.max(data.budget?.calories_kcal || 2000, ...(weekly.days || []).map((d) => d.calories_kcal))
    : 2000;

  return (
    <div className="mx-auto max-w-5xl px-4 py-6 sm:py-8 space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-extrabold tracking-tight text-[#151B16]">Daily Intake Log</h1>
          <p className="text-sm text-[#5A655D]">
            Track local-day servings against your personalized calorie, protein, sugar &amp; sodium targets.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <div className="relative">
            <Calendar className="pointer-events-none h-4 w-4 text-[#5A655D] absolute left-3 top-1/2 -translate-y-1/2" aria-hidden="true" />
            <input
              type="date"
              aria-label="Select date"
              value={day}
              onChange={(e) => setDay(e.target.value)}
              className="input-lab pl-9 font-mono text-xs w-auto"
            />
          </div>
          <button
            type="button"
            onClick={() => setShowAdd((v) => !v)}
            className="btn-primary inline-flex items-center gap-1.5 px-4 text-xs"
          >
            <Plus className="h-4 w-4" aria-hidden="true" />
            Quick Add
          </button>
        </div>
      </div>

      {error && (
        <div role="alert" className="rounded-xl border border-[#FECACA] bg-[#FEF2F2] p-3 text-sm text-[#991B1B]">
          {error}
        </div>
      )}

      {showAdd && (
        <form onSubmit={handleAddManual} className="lab-card p-5 space-y-4 animate-fade-up">
          <h2 className="text-sm font-bold text-[#151B16]">Log a Food Manually</h2>
          <div className="grid sm:grid-cols-3 gap-3">
            <input
              type="text"
              required
              placeholder="Food name (e.g. Greek Yogurt)"
              value={form.product_name}
              onChange={(e) => setForm((f) => ({ ...f, product_name: e.target.value }))}
              className="input-lab sm:col-span-2"
            />
            <input
              type="number"
              min="1"
              placeholder="Grams"
              value={form.grams}
              onChange={(e) => setForm((f) => ({ ...f, grams: e.target.value }))}
              className="input-lab font-mono"
            />
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
            {[
              ['calories_kcal', 'Calories (kcal)'],
              ['protein_g', 'Protein (g)'],
              ['sugars_g', 'Sugars (g)'],
              ['sodium_mg', 'Sodium (mg)'],
            ].map(([key, label]) => (
              <div key={key}>
                <label className="block text-[11px] font-semibold text-[#5A655D] mb-1">{label}</label>
                <input
                  type="number"
                  step="0.1"
                  min="0"
                  value={form[key]}
                  onChange={(e) => setForm((f) => ({ ...f, [key]: e.target.value }))}
                  className="input-lab font-mono text-xs"
                />
              </div>
            ))}
          </div>
          <div className="flex justify-end gap-2">
            <button type="button" onClick={() => setShowAdd(false)} className="btn-secondary px-4 text-xs">Cancel</button>
            <button type="submit" disabled={saving} className="btn-primary px-5 text-xs">
              {saving ? 'Saving...' : 'Add Entry'}
            </button>
          </div>
        </form>
      )}

      {/* Daily Budget Bars */}
      <section className="grid grid-cols-2 lg:grid-cols-3 gap-3.5">
        {BUDGET_CARDS.map((b) => {
          const val = data.totals?.[b.key] ?? 0;
          const target = data.budget?.[b.key] ?? 1;
          const pct = Math.min(100, Math.round((val / target) * 100));
          const over = !b.goodHigh && val > target;
          const barCls = over ? 'bg-[#B91C1C]' : !b.goodHigh && pct >= 75 ? 'bg-[#D97706]' : 'bg-[#0F7657]';
          return (
            <div key={b.key} className="lab-card p-4 space-y-2">
              <div className="flex items-center justify-between text-xs font-semibold text-[#5A655D]">
                <span>{b.label}</span>
                <span className={`font-mono tabular-nums ${over ? 'text-[#B91C1C] font-bold' : ''}`}>{pct}%</span>
              </div>
              <p className="font-mono text-xl font-extrabold text-[#151B16] tabular-nums">
                {b.unit === 'kcal' || b.unit === 'mg' ? Math.round(val) : val.toFixed(1)}
                <span className="ml-1 text-xs font-medium text-[#5A655D]">/ {target} {b.unit}</span>
              </p>
              <div className="h-2 w-full rounded-full bg-[#EEF1EB] overflow-hidden">
                <div className={`h-full rounded-full transition-all ${barCls}`} style={{ width: `${pct}%` }} />
              </div>
            </div>
          );
        })}
      </section>

      {/* Weekly Nutrition Digest */}
      {weekly && (
        <section className="lab-card p-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="flex items-center gap-2 text-sm font-bold text-[#151B16]">
              <TrendingUp className="h-4 w-4 text-[#0F7657]" aria-hidden="true" />
              7-Day Nutrition Digest
            </h2>
            <div className="flex flex-wrap gap-2 text-[11px] font-semibold">
              <span className="rounded-full bg-[#ECFDF3] border border-[#BBF7D0] px-2.5 py-0.5 text-[#15803D]">
                Safe: {weekly.scan_verdicts?.Safe ?? 0}
              </span>
              <span className="rounded-full bg-[#FFFBEB] border border-[#FDE68A] px-2.5 py-0.5 text-[#B45309]">
                Limit: {weekly.scan_verdicts?.Limit ?? 0}
              </span>
              <span className="rounded-full bg-[#FEF2F2] border border-[#FECACA] px-2.5 py-0.5 text-[#B91C1C]">
                Avoid: {weekly.scan_verdicts?.Avoid ?? 0}
              </span>
            </div>
          </div>

          <div className="grid grid-cols-7 gap-2 items-end h-24 pt-2">
            {(weekly.days || []).map((d) => {
              const hPct = Math.max(6, Math.round((d.calories_kcal / maxWeekCal) * 100));
              const isSelected = d.day_key === day;
              return (
                <button
                  key={d.day_key}
                  type="button"
                  onClick={() => setDay(d.day_key)}
                  className="flex flex-col items-center gap-1 h-full justify-end"
                  title={`${d.day_key}: ${Math.round(d.calories_kcal)} kcal`}
                >
                  <div className="w-full max-w-[34px] rounded-t-lg bg-[#EEF1EB] h-16 flex items-end overflow-hidden">
                    <div
                      className={`w-full rounded-t-lg transition-all ${isSelected ? 'bg-[#0F7657]' : 'bg-[#73B59E]'}`}
                      style={{ height: `${hPct}%` }}
                    />
                  </div>
                  <span className={`font-mono text-[10px] ${isSelected ? 'font-bold text-[#0F7657]' : 'text-[#5A655D]'}`}>
                    {d.day_key.slice(8)}
                  </span>
                </button>
              );
            })}
          </div>

          <p className="text-xs text-[#5A655D] font-mono tabular-nums">
            Logged-day avg: {Math.round(weekly.averages?.calories_kcal || 0)} kcal · P {weekly.averages?.protein_g || 0}g · Sugar {weekly.averages?.sugars_g || 0}g · Na {Math.round(weekly.averages?.sodium_mg || 0)}mg
            {weekly.avg_score_7d != null ? ` · Avg scan score ${weekly.avg_score_7d}/100` : ''}
          </p>
        </section>
      )}

      {/* Logged Items */}
      <section className="space-y-3">
        <h2 className="flex items-center gap-2 text-base font-bold text-[#151B16]">
          <Flame className="h-4.5 w-4.5 text-[#0F7657]" aria-hidden="true" />
          Logged Servings ({data.entries?.length || 0})
        </h2>

        {loading ? (
          <div className="space-y-2.5">
            <div className="skeleton h-16" />
            <div className="skeleton h-16" />
          </div>
        ) : !data.entries?.length ? (
          <div className="lab-card p-10 text-center space-y-3">
            <ScanLine className="mx-auto h-8 w-8 text-[#8A948C]" aria-hidden="true" />
            <p className="font-bold text-[#151B16]">Nothing logged for {day}</p>
            <p className="text-xs text-[#5A655D] max-w-sm mx-auto">
              Open any scan result and tap &ldquo;Log Today&rdquo; in the Portion Calculator, or use Quick Add above.
            </p>
            <Link to="/" className="btn-primary inline-flex items-center px-5 text-xs">
              Scan a Product
            </Link>
          </div>
        ) : (
          <ul className="space-y-2.5">
            {data.entries.map((entry) => (
              <li key={entry.id} className="lab-card p-4 flex items-center justify-between gap-3">
                <div className="min-w-0">
                  {entry.scan_id ? (
                    <Link to={`/results/${entry.scan_id}`} className="font-bold text-sm text-[#151B16] hover:text-[#0F7657] truncate block">
                      {entry.product_name}
                    </Link>
                  ) : (
                    <p className="font-bold text-sm text-[#151B16] truncate">{entry.product_name}</p>
                  )}
                  <p className="mt-0.5 font-mono text-xs text-[#5A655D] tabular-nums">
                    {entry.grams}g · {Math.round(entry.calories_kcal)} kcal · P {entry.protein_g}g · Sugar {entry.sugars_g}g · Na {Math.round(entry.sodium_mg)}mg
                  </p>
                </div>
                <button
                  type="button"
                  onClick={() => handleDelete(entry.id)}
                  aria-label={`Delete ${entry.product_name}`}
                  className="rounded-xl p-2 text-[#8A948C] hover:bg-[#FEF2F2] hover:text-[#B91C1C]"
                >
                  <Trash2 className="h-4 w-4" aria-hidden="true" />
                </button>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}
