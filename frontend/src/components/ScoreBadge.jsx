const GRADE_STYLES = {
  A: { bg: 'bg-emerald-600', ring: 'ring-emerald-200', label: 'Excellent nutritional profile' },
  B: { bg: 'bg-lime-600', ring: 'ring-lime-200', label: 'Good nutritional profile' },
  C: { bg: 'bg-amber-500', ring: 'ring-amber-200', label: 'Moderate nutritional profile' },
  D: { bg: 'bg-orange-500', ring: 'ring-orange-200', label: 'Limit frequent intake' },
  E: { bg: 'bg-rose-600', ring: 'ring-rose-200', label: 'Poor nutritional profile' },
};

export default function ScoreBadge({ grade = 'C', score = 50, breakdown }) {
  const style = GRADE_STYLES[grade] || GRADE_STYLES.C;
  const neg = breakdown?.negative_points;
  const pos = breakdown?.positive_points;

  return (
    <section
      aria-label={`Nutrition score ${grade}, ${score} out of 100`}
      className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm"
    >
      <div className="flex items-center gap-4">
        <div
          className={`flex h-16 w-16 shrink-0 items-center justify-center rounded-2xl text-3xl font-extrabold text-white ring-4 ${style.bg} ${style.ring}`}
        >
          {grade}
        </div>
        <div>
          <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">
            Nutri-Score 2023 (Deterministic)
          </p>
          <p className="text-2xl font-bold text-slate-900">
            {score} <span className="text-sm font-medium text-slate-500">/ 100</span>
          </p>
          <p className="text-sm text-slate-600">{style.label}</p>
        </div>
      </div>

      {neg && pos && (
        <div className="mt-4 grid grid-cols-2 gap-3 border-t border-slate-100 pt-4 text-xs text-slate-600">
          <div className="rounded-lg bg-rose-50/70 p-2.5">
            <p className="font-semibold text-rose-800">Negative Points (N): {neg.total}</p>
            <p className="mt-1">
              Energy {neg.energy} · Sugar {neg.sugars} · Sat Fat {neg.saturated_fat} · Salt {neg.salt}
              {neg.trans_fat_penalty > 0 ? ` · Trans Fat +${neg.trans_fat_penalty}` : ''}
            </p>
          </div>
          <div className="rounded-lg bg-emerald-50/70 p-2.5">
            <p className="font-semibold text-emerald-800">Positive Points (P): {pos.total}</p>
            <p className="mt-1">
              Fibre {pos.fibre} · Protein {pos.protein}
              {pos.protein_capped_by_nutriscore_rule ? ' (capped: N ≥ 11)' : ''}
            </p>
          </div>
        </div>
      )}

      {breakdown?.notes?.length > 0 && (
        <ul className="mt-3 space-y-1 text-xs text-amber-800">
          {breakdown.notes.map((note, idx) => (
            <li key={idx}>• {note}</li>
          ))}
        </ul>
      )}
    </section>
  );
}
