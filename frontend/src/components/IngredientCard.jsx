const SOURCE_BADGE = {
  seed: { label: 'Curated Dictionary', cls: 'bg-emerald-50 text-emerald-700 border-emerald-200' },
  client_ai: { label: 'Local Browser AI', cls: 'bg-indigo-50 text-indigo-700 border-indigo-200' },
  pending: { label: 'Pending AI', cls: 'bg-slate-100 text-slate-600 border-slate-200' },
};

export default function IngredientCard({ item }) {
  const badge = SOURCE_BADGE[item.source] || SOURCE_BADGE.seed;

  return (
    <article className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div>
          <h3 className="font-semibold text-slate-900">{item.display_name}</h3>
          {item.raw_name.toLowerCase() !== item.display_name.toLowerCase() && (
            <p className="text-xs text-slate-500">Listed as: {item.raw_name}</p>
          )}
        </div>
        <div className="flex items-center gap-1.5">
          <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-medium capitalize text-slate-700">
            {item.category}
          </span>
          <span className={`rounded-full border px-2.5 py-0.5 text-[11px] font-medium ${badge.cls}`}>
            {badge.label}
          </span>
        </div>
      </div>

      <p className="mt-2.5 text-sm text-slate-700 leading-relaxed">{item.explanation}</p>
      <p className="mt-2 text-xs text-slate-600">
        <span className="font-semibold text-slate-800">Health notes:</span> {item.health_concerns}
      </p>
    </article>
  );
}
