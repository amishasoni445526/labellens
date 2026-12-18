import { AlertTriangle, ShieldAlert, ShieldCheck } from 'lucide-react';

export default function AllergenAlert({ allergens = [] }) {
  if (!allergens.length) {
    return (
      <section
        aria-label="Allergen summary"
        className="flex items-center gap-3 rounded-2xl border border-[#BBF7D0] bg-[#ECFDF3] p-4 text-sm text-[#14532D]"
      >
        <ShieldCheck className="h-5 w-5 shrink-0 text-[#15803D]" aria-hidden="true" />
        <div>
          <p className="font-bold">No common allergens matched</p>
          <p className="text-xs text-[#166534]">
            Deterministic keyword check found no major allergens or custom-avoid items in the extracted text.
          </p>
        </div>
      </section>
    );
  }

  const contains = allergens.filter((h) => h.severity !== 'may_contain');
  const traces = allergens.filter((h) => h.severity === 'may_contain');

  return (
    <section
      role="alert"
      aria-label="Detected allergens"
      className="lab-card p-5 space-y-4 border-[#FECACA] bg-[#FEF2F2]/60"
    >
      {contains.length > 0 && (
        <div>
          <div className="flex items-center gap-2 font-bold text-[#991B1B] text-sm">
            <ShieldAlert className="h-5 w-5 shrink-0 text-[#B91C1C]" aria-hidden="true" />
            <h2>Contains Allergens / Avoid Flags ({contains.length})</h2>
          </div>
          <div className="mt-2.5 flex flex-wrap gap-2">
            {contains.map((hit) => (
              <div
                key={`c-${hit.allergen}`}
                className="rounded-xl border border-[#FECACA] bg-white px-3 py-1.5 text-xs shadow-2xs"
              >
                <span className="font-bold text-[#991B1B]">{hit.allergen}</span>{' '}
                <span className="text-[#5A655D]">({hit.matched_terms.join(', ')})</span>
                {hit.source === 'custom_avoid' && (
                  <span className="ml-1.5 rounded-full bg-[#FEF2F2] px-1.5 py-0.5 text-[10px] font-semibold text-[#B91C1C]">
                    Your avoid list
                  </span>
                )}
                {hit.source === 'client_ai' && (
                  <span className="ml-1.5 rounded-full bg-[#EEF1EB] px-1.5 py-0.5 text-[10px] font-semibold text-[#151B16]">
                    AI hint
                  </span>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      {traces.length > 0 && (
        <div className={contains.length > 0 ? 'border-t border-[#FECACA] pt-3' : ''}>
          <div className="flex items-center gap-2 font-bold text-[#92400E] text-sm">
            <AlertTriangle className="h-4.5 w-4.5 shrink-0 text-[#B45309]" aria-hidden="true" />
            <h3>May Contain / Shared Equipment Traces ({traces.length})</h3>
          </div>
          <div className="mt-2 flex flex-wrap gap-2">
            {traces.map((hit) => (
              <div
                key={`t-${hit.allergen}`}
                className="rounded-xl border border-[#FDE68A] bg-[#FFFBEB] px-3 py-1.5 text-xs"
              >
                <span className="font-bold text-[#92400E]">{hit.allergen}</span>{' '}
                <span className="text-[#78350F]">({hit.matched_terms.join(', ')})</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </section>
  );
}
