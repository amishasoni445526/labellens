import {
  CheckCircle2,
  HeartPulse,
  ShieldAlert,
  Maximize2,
  AlertTriangle,
  Repeat2,
  Activity,
} from 'lucide-react';
import ShoppingLinks from './ShoppingLinks';

const GRADE_BG = {
  A: 'bg-[#15803D] text-white',
  B: 'bg-[#4D7C0F] text-white',
  C: 'bg-[#B45309] text-white',
  D: 'bg-[#C2410C] text-white',
  E: 'bg-[#B91C1C] text-white',
  'N/A': 'bg-[#64748B] text-white',
};

const VERDICT_META = {
  Safe: {
    card: 'border-[#BBF7D0] bg-[#ECFDF3]/75',
    badge: 'bg-[#15803D] text-white',
    icon: CheckCircle2,
  },
  Limit: {
    card: 'border-[#FDE68A] bg-[#FFFBEB]/85',
    badge: 'bg-[#B45309] text-white',
    icon: HeartPulse,
  },
  Avoid: {
    card: 'border-[#FECACA] bg-[#FEF2F2]/90',
    badge: 'bg-[#B91C1C] text-white',
    icon: ShieldAlert,
  },
};

export default function SimpleReportSummary({ scan, onExpandFull }) {
  if (!scan) return null;
  const report = scan.health_report || {};
  const verdict = report.verdict || 'Limit';
  const vMeta = VERDICT_META[verdict] || VERDICT_META.Limit;
  const VIcon = vMeta.icon;
  const per100 = scan.score_breakdown?.per_100g || {};

  const kcal = per100.energy_kj != null ? Math.round(per100.energy_kj / 4.184) : null;
  const sugars = per100.sugars_g;
  const protein = per100.protein_g;
  const sodium = per100.salt_g != null ? Math.round(per100.salt_g * 400) : null;
  const sugarTsp = sugars != null ? (sugars / 4).toFixed(1) : null;

  const contains = (scan.allergens || []).filter((a) => a.severity !== 'may_contain');
  const traces = (scan.allergens || []).filter((a) => a.severity === 'may_contain');
  const topReasons = (report.condition_impacts || []).slice(0, 2);
  const topTip = (report.compensation_tips || [])[0] || '';
  const topSwap = (report.recommended_swaps || [])[0] || null;
  const nova = scan.off_meta?.nova_group;

  return (
    <section
      aria-label="Simple summary view"
      className="lab-card p-5 sm:p-6 space-y-4 animate-fade-up"
    >
      {/* Top verdict strip */}
      <div className={`rounded-2xl border p-4 flex flex-wrap items-center justify-between gap-3 ${vMeta.card}`}>
        <div className="flex items-center gap-3.5 min-w-0">
          <div
            className={`flex h-14 w-14 shrink-0 items-center justify-center rounded-2xl text-2xl font-extrabold shadow-xs ${
              GRADE_BG[scan.score_grade] || GRADE_BG['N/A']
            }`}
          >
            {scan.score_grade}
          </div>
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2">
              <span className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-[11px] font-extrabold uppercase ${vMeta.badge}`}>
                <VIcon className="h-3 w-3" aria-hidden="true" />
                {verdict}
              </span>
              <span className="font-mono text-xs font-bold text-[#151B16] tabular-nums">
                {scan.score_numeric != null ? `${scan.score_numeric}/100` : 'No nutrition'}
              </span>
              {nova && (
                <span className="rounded-full bg-white/90 border border-[#E2E6DE] px-2 py-0.5 font-mono text-[10px] font-semibold text-[#5A655D]">
                  NOVA {nova}
                </span>
              )}
            </div>
            <p className="mt-1 text-sm sm:text-base font-extrabold text-[#151B16] leading-snug">
              {report.headline || `${scan.product_name} — ${verdict}`}
            </p>
            {report.safe_serving_grams !== null && report.safe_serving_grams !== undefined && (
              <p className="mt-0.5 text-xs font-semibold text-[#4A554D]">
                Max: <span className="font-mono font-bold text-[#151B16]">{report.safe_serving_grams}g/day</span>
                {report.portion_equivalent ? ` (${report.portion_equivalent})` : ''}
              </p>
            )}
          </div>
        </div>
      </div>

      {/* 4 quick numbers per 100g */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5">
        {[
          { label: 'Calories', value: kcal != null ? `${kcal}` : '—', unit: kcal != null ? 'kcal' : '' },
          { label: 'Sugar', value: sugars != null ? `${sugars}g` : '—', unit: sugarTsp != null ? `≈ ${sugarTsp} tsp` : '' },
          { label: 'Protein', value: protein != null ? `${protein}g` : '—', unit: 'per 100g' },
          { label: 'Sodium', value: sodium != null ? `${sodium}` : '—', unit: sodium != null ? 'mg' : '' },
        ].map((m) => (
          <div key={m.label} className="rounded-xl border border-[#E2E6DE] bg-[#F6F7F4]/80 p-3 text-center">
            <p className="text-[10px] font-bold uppercase tracking-wider text-[#5A655D]">{m.label}</p>
            <p className="mt-0.5 font-mono text-lg font-extrabold text-[#151B16] tabular-nums">{m.value}</p>
            {m.unit && <p className="text-[10px] text-[#5A655D] font-medium">{m.unit}</p>}
          </div>
        ))}
      </div>

      {/* Compact allergen line */}
      {contains.length > 0 || traces.length > 0 ? (
        <div className="flex flex-wrap items-center gap-1.5 rounded-xl border border-[#FECACA] bg-[#FEF2F2]/80 px-3.5 py-2.5 text-xs text-[#991B1B]">
          <AlertTriangle className="h-3.5 w-3.5 shrink-0 text-[#B91C1C]" aria-hidden="true" />
          {contains.length > 0 && (
            <span>
              <strong>Contains:</strong> {contains.map((a) => a.allergen).join(', ')}
            </span>
          )}
          {traces.length > 0 && (
            <span className="text-[#92400E]">
              {contains.length > 0 ? ' · ' : ''}
              <strong>Traces:</strong> {traces.map((a) => a.allergen).join(', ')}
            </span>
          )}
        </div>
      ) : (
        <p className="text-xs font-semibold text-[#15803D] bg-[#ECFDF3] border border-[#BBF7D0] rounded-xl px-3.5 py-2">
          No common allergens matched.
        </p>
      )}

      {/* Top 1-2 takeaways */}
      {topReasons.length > 0 && (
        <ul className="space-y-1 text-xs sm:text-sm text-[#313A33]">
          {topReasons.map((reason, idx) => (
            <li key={idx} className="flex items-start gap-2">
              <span className="mt-2 h-1.5 w-1.5 shrink-0 rounded-full bg-[#0F7657]" />
              <span>{reason}</span>
            </li>
          ))}
        </ul>
      )}

      {/* 1-line balance tip */}
      {topTip && (
        <div
          className={`flex items-start gap-2 rounded-xl border px-3.5 py-2.5 text-xs ${
            report.can_compensate === false
              ? 'border-[#FECACA] bg-[#FEF2F2] text-[#991B1B] font-semibold'
              : 'border-[#E2E6DE] bg-[#F6F7F4] text-[#313A33]'
          }`}
        >
          <Activity className="h-3.5 w-3.5 shrink-0 mt-0.5" aria-hidden="true" />
          <span>{topTip}</span>
        </div>
      )}

      {/* Single top better swap + shopping links */}
      {topSwap && verdict !== 'Safe' && (
        <div className="rounded-xl border border-[#B7DFCE] bg-[#E8F5EF]/60 p-3.5 space-y-1">
          <p className="flex items-center gap-1.5 text-xs font-bold text-[#0F7657]">
            <Repeat2 className="h-3.5 w-3.5" aria-hidden="true" />
            Better Swap: <span className="text-[#151B16]">{topSwap.name}</span>
          </p>
          <p className="text-[11px] text-[#4A554D]">{topSwap.reason}</p>
          <ShoppingLinks links={topSwap.links} query={topSwap.name} />
        </div>
      )}

      {/* Expand CTA */}
      <button
        type="button"
        onClick={onExpandFull}
        className="btn-secondary w-full inline-flex items-center justify-center gap-2 text-xs sm:text-sm"
      >
        <Maximize2 className="h-4 w-4" aria-hidden="true" />
        See Full Breakdown, Ingredients &amp; Tools
      </button>
    </section>
  );
}
