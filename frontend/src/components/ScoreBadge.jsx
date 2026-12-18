import { Info, Leaf, Factory } from 'lucide-react';

const GRADE_STYLES = {
  A: { bg: 'bg-[#15803D]', text: 'text-[#15803D]', soft: 'bg-[#ECFDF3] border-[#BBF7D0]', label: 'Excellent nutritional profile' },
  B: { bg: 'bg-[#4D7C0F]', text: 'text-[#4D7C0F]', soft: 'bg-[#F7FEE7] border-[#D9F99D]', label: 'Good nutritional profile' },
  C: { bg: 'bg-[#B45309]', text: 'text-[#B45309]', soft: 'bg-[#FFFBEB] border-[#FDE68A]', label: 'Moderate nutritional profile' },
  D: { bg: 'bg-[#C2410C]', text: 'text-[#C2410C]', soft: 'bg-[#FFF7ED] border-[#FED7AA]', label: 'Limit frequent intake' },
  E: { bg: 'bg-[#B91C1C]', text: 'text-[#B91C1C]', soft: 'bg-[#FEF2F2] border-[#FECACA]', label: 'Poor nutritional profile' },
  'N/A': { bg: 'bg-[#64748B]', text: 'text-[#475569]', soft: 'bg-[#F1F5F9] border-[#CBD5E1]', label: 'Nutrition facts missing — scan table to score' },
};

const NOVA_META = {
  1: { label: 'NOVA 1 · Unprocessed', cls: 'bg-[#ECFDF3] text-[#15803D] border-[#BBF7D0]' },
  2: { label: 'NOVA 2 · Culinary Ingredient', cls: 'bg-[#F7FEE7] text-[#4D7C0F] border-[#D9F99D]' },
  3: { label: 'NOVA 3 · Processed', cls: 'bg-[#FFFBEB] text-[#B45309] border-[#FDE68A]' },
  4: { label: 'NOVA 4 · Ultra-Processed', cls: 'bg-[#FEF2F2] text-[#B91C1C] border-[#FECACA]' },
};

const GRADES = ['A', 'B', 'C', 'D', 'E'];

export default function ScoreBadge({ grade = 'N/A', score = null, breakdown, offMeta = {} }) {
  const safeGrade = GRADE_STYLES[grade] ? grade : 'N/A';
  const style = GRADE_STYLES[safeGrade];
  const neg = breakdown?.negative_points;
  const pos = breakdown?.positive_points;
  const isMissing = score === null || score === undefined || safeGrade === 'N/A';
  const nova = offMeta?.nova_group ? NOVA_META[offMeta.nova_group] : null;
  const eco = offMeta?.ecoscore_grade;
  const category = breakdown?.product_category;

  return (
    <section
      aria-label={isMissing ? 'Nutrition score unavailable' : `Nutrition score ${safeGrade}, ${score} out of 100`}
      className="lab-card p-5 sm:p-6 space-y-4 animate-fade-up"
    >
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-4">
          <div
            className={`flex h-16 w-16 shrink-0 items-center justify-center rounded-2xl font-extrabold text-white shadow-sm ${
              isMissing ? 'text-xl' : 'text-3xl'
            } ${style.bg}`}
          >
            {safeGrade}
          </div>
          <div>
            <p className="text-[11px] font-bold uppercase tracking-wider text-[#5A655D]">
              Nutri-Score 2023{category === 'beverage' ? ' · Beverage' : category === 'oil_or_cheese' ? ' · Fat / Cheese' : ''}
            </p>
            <p className="mt-0.5 text-2xl sm:text-3xl font-extrabold tracking-tight text-[#151B16] font-mono tabular-nums">
              {isMissing ? 'Incomplete' : score}
              {!isMissing && (
                <span className="ml-1 text-sm font-medium text-[#5A655D]">/ 100</span>
              )}
            </p>
            <p className="text-xs sm:text-sm text-[#5A655D]">{style.label}</p>
          </div>
        </div>

        {(nova || eco) && (
          <div className="flex flex-wrap gap-2">
            {nova && (
              <span className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-semibold ${nova.cls}`}>
                <Factory className="h-3.5 w-3.5" aria-hidden="true" />
                {nova.label}
              </span>
            )}
            {eco && (
              <span className="inline-flex items-center gap-1.5 rounded-full border border-[#BBF7D0] bg-[#ECFDF3] px-3 py-1 text-xs font-semibold text-[#15803D]">
                <Leaf className="h-3.5 w-3.5" aria-hidden="true" />
                Eco-Score {eco}
              </span>
            )}
          </div>
        )}
      </div>

      {/* Horizontal A-E scale */}
      {!isMissing && (
        <div className="grid grid-cols-5 gap-1.5 pt-1" aria-hidden="true">
          {GRADES.map((g) => {
            const active = g === safeGrade;
            return (
              <div key={g} className="flex flex-col items-center gap-1">
                <div
                  className={`h-2 w-full rounded-full transition-all ${GRADE_STYLES[g].bg} ${
                    active ? 'opacity-100 scale-y-150' : 'opacity-25'
                  }`}
                />
                <span
                  className={`text-[10px] font-bold font-mono ${
                    active ? GRADE_STYLES[g].text : 'text-[#8A948C]'
                  }`}
                >
                  {g}
                </span>
              </div>
            );
          })}
        </div>
      )}

      {!isMissing && neg && pos && (
        <div className="grid sm:grid-cols-2 gap-3 border-t border-[#E2E6DE] pt-4 text-xs">
          <div className="rounded-xl border border-[#FECACA] bg-[#FEF2F2]/70 p-3">
            <div className="flex items-center justify-between font-bold text-[#991B1B]">
              <span>Negative Points (N)</span>
              <span className="font-mono tabular-nums">{neg.total}</span>
            </div>
            <p className="mt-1.5 text-[#7F1D1D] font-mono tabular-nums text-[11px] leading-relaxed">
              Energy {neg.energy} · Sugar {neg.sugars} · Sat Fat {neg.saturated_fat} · Salt {neg.salt}
              {neg.trans_fat_penalty > 0 ? ` · Trans +${neg.trans_fat_penalty}` : ''}
            </p>
          </div>
          <div className="rounded-xl border border-[#BBF7D0] bg-[#ECFDF3]/70 p-3">
            <div className="flex items-center justify-between font-bold text-[#166534]">
              <span>Positive Points (P)</span>
              <span className="font-mono tabular-nums">{pos.total}</span>
            </div>
            <p className="mt-1.5 text-[#14532D] font-mono tabular-nums text-[11px] leading-relaxed">
              Fibre {pos.fibre} · Protein {pos.protein}
              {pos.protein_capped_by_nutriscore_rule ? ' (capped: N ≥ 11)' : ''}
            </p>
          </div>
        </div>
      )}

      {breakdown?.notes?.length > 0 && (
        <div className="flex items-start gap-2 rounded-xl bg-[#EEF1EB] px-3.5 py-2.5 text-xs text-[#4A554D]">
          <Info className="h-4 w-4 shrink-0 mt-0.5 text-[#5A655D]" aria-hidden="true" />
          <ul className="space-y-0.5">
            {breakdown.notes.map((note, idx) => (
              <li key={idx}>{note}</li>
            ))}
          </ul>
        </div>
      )}
    </section>
  );
}
