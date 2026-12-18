import { useState } from 'react';
import { Search } from 'lucide-react';
import { MEDICAL_CONDITION_GROUPS } from '../constants/healthOptions';

export default function MedicalConditionPicker({ selected = [], onToggle, compact = false }) {
  const [filter, setFilter] = useState('');
  const q = filter.trim().toLowerCase();

  return (
    <div className="space-y-2.5">
      <div className="flex flex-wrap items-center gap-2">
        <div className="relative flex-1 min-w-[180px]">
          <Search className="pointer-events-none h-3.5 w-3.5 text-[#8A948C] absolute left-3 top-1/2 -translate-y-1/2" aria-hidden="true" />
          <input
            type="search"
            value={filter}
            onChange={(e) => setFilter(e.target.value)}
            placeholder="Search 39 conditions (e.g. PCOD, Gout, Allergy, GERD...)"
            aria-label="Search medical conditions"
            className="input-lab pl-8 py-1.5 text-xs min-h-[36px]"
          />
        </div>
        {selected.length > 0 && (
          <span className="rounded-full bg-[#E8F5EF] border border-[#B7DFCE] px-2.5 py-0.5 text-[11px] font-bold text-[#0F7657]">
            {selected.length} selected
          </span>
        )}
      </div>

      <div className={`space-y-3 ${compact ? 'max-h-60 overflow-y-auto pr-1' : 'max-h-80 overflow-y-auto pr-1'}`}>
        {MEDICAL_CONDITION_GROUPS.map((group) => {
          const visible = q
            ? group.items.filter((item) => item.toLowerCase().includes(q) || group.category.toLowerCase().includes(q))
            : group.items;
          if (!visible.length) return null;

          return (
            <div key={group.category} className="space-y-1.5">
              <p className="text-[10px] font-bold uppercase tracking-wider text-[#5A655D]">
                {group.category}
              </p>
              <div className="flex flex-wrap gap-1.5">
                {visible.map((cond) => {
                  const active = selected.includes(cond);
                  return (
                    <button
                      key={cond}
                      type="button"
                      onClick={() => onToggle(cond)}
                      aria-pressed={active}
                      className={`rounded-full border px-2.5 py-1 text-[11px] font-semibold transition ${
                        active
                          ? 'border-[#0F7657] bg-[#E8F5EF] text-[#0F7657]'
                          : 'border-[#DCE1D7] bg-white text-[#5A655D] hover:bg-[#F6F7F4]'
                      }`}
                    >
                      {cond}
                    </button>
                  );
                })}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
