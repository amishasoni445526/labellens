import { AlertTriangle, ShieldCheck } from 'lucide-react';

export default function AllergenAlert({ allergens = [] }) {
  if (!allergens.length) {
    return (
      <section
        aria-label="Allergen summary"
        className="flex items-center gap-3 rounded-2xl border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-900"
      >
        <ShieldCheck className="h-5 w-5 shrink-0 text-emerald-700" aria-hidden="true" />
        <div>
          <p className="font-semibold">No common allergens matched</p>
          <p className="text-xs text-emerald-800">
            Deterministic keyword check found no major allergens in the extracted ingredients.
          </p>
        </div>
      </section>
    );
  }

  return (
    <section
      role="alert"
      aria-label="Detected allergens"
      className="rounded-2xl border border-rose-200 bg-rose-50 p-4 text-rose-950"
    >
      <div className="flex items-center gap-2 font-semibold text-rose-900">
        <AlertTriangle className="h-5 w-5 shrink-0 text-rose-600" aria-hidden="true" />
        <h2>Allergen Warnings ({allergens.length})</h2>
      </div>
      <div className="mt-3 flex flex-wrap gap-2">
        {allergens.map((hit) => (
          <div
            key={hit.allergen}
            className="rounded-xl border border-rose-200 bg-white px-3 py-1.5 text-xs shadow-xs"
          >
            <span className="font-bold text-rose-800">{hit.allergen}</span>{' '}
            <span className="text-slate-600">({hit.matched_terms.join(', ')})</span>
            {hit.source === 'client_ai' && (
              <span className="ml-1.5 rounded bg-indigo-100 px-1.5 py-0.5 text-[10px] font-medium text-indigo-800">
                AI hint
              </span>
            )}
          </div>
        ))}
      </div>
    </section>
  );
}
