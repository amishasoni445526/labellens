const SOURCE_BADGE = {
  seed: { label: 'Curated Dictionary', cls: 'bg-[#E8F5EF] text-[#0F7657] border-[#B7DFCE]' },
  groq_ai: { label: 'Groq AI', cls: 'bg-[#EFF6FF] text-[#1D4ED8] border-[#BFDBFE]' },
  client_ai: { label: 'Local Browser AI', cls: 'bg-[#F4F3FF] text-[#4338CA] border-[#DDD6FE]' },
  pending: { label: 'Pending AI', cls: 'bg-[#EEF1EB] text-[#5A655D] border-[#DCE1D7]' },
};

export default function IngredientCard({ item }) {
  const badge = SOURCE_BADGE[item.source] || SOURCE_BADGE.seed;

  return (
    <article className="lab-card p-4 hover:border-[#CFD6C9] transition">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div>
          <h3 className="font-bold text-[#151B16] text-sm sm:text-[15px]">{item.display_name}</h3>
          {item.raw_name.toLowerCase() !== item.display_name.toLowerCase() && (
            <p className="text-[11px] text-[#5A655D] mt-0.5">Listed as: {item.raw_name}</p>
          )}
        </div>
        <div className="flex flex-wrap items-center gap-1.5">
          <span className="rounded-full bg-[#EEF1EB] px-2.5 py-0.5 text-[11px] font-semibold capitalize text-[#4A554D]">
            {item.category}
          </span>
          <span className={`rounded-full border px-2.5 py-0.5 text-[11px] font-semibold ${badge.cls}`}>
            {badge.label}
          </span>
        </div>
      </div>

      <p className="mt-2.5 text-sm text-[#313A33] leading-relaxed">{item.explanation}</p>
      <p className="mt-2 text-xs text-[#5A655D]">
        <span className="font-bold text-[#151B16]">Health notes:</span> {item.health_concerns}
      </p>
    </article>
  );
}
