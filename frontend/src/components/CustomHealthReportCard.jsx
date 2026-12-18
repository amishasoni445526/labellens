import { useState } from 'react';
import {
  HeartPulse,
  ShieldAlert,
  CheckCircle2,
  Dumbbell,
  Lightbulb,
  Users,
  Scale,
  Activity,
  Repeat2,
  AlertTriangle,
} from 'lucide-react';
import ShoppingLinks from './ShoppingLinks';

const VERDICT_STYLES = {
  Safe: {
    border: 'border-[#BBF7D0] bg-[#ECFDF3]/80',
    badge: 'bg-[#15803D] text-white',
    pill: 'bg-[#ECFDF3] text-[#15803D] border-[#BBF7D0]',
    icon: CheckCircle2,
  },
  Limit: {
    border: 'border-[#FDE68A] bg-[#FFFBEB]/85',
    badge: 'bg-[#B45309] text-white',
    pill: 'bg-[#FFFBEB] text-[#B45309] border-[#FDE68A]',
    icon: HeartPulse,
  },
  Avoid: {
    border: 'border-[#FECACA] bg-[#FEF2F2]/90',
    badge: 'bg-[#B91C1C] text-white',
    pill: 'bg-[#FEF2F2] text-[#B91C1C] border-[#FECACA]',
    icon: ShieldAlert,
  },
};

export default function CustomHealthReportCard({
  report,
  familyVerdicts = [],
  onTogglePersonalized,
  toggling = false,
}) {
  const [activeTab, setActiveTab] = useState(
    report?.verdict && report.verdict !== 'Safe' ? 'portion' : null
  );

  if (!report) return null;
  const style = VERDICT_STYLES[report.verdict] || VERDICT_STYLES.Limit;
  const Icon = style.icon;
  const isPersonalized = report.is_personalized !== false;

  const toggleTab = (tabId) => {
    setActiveTab((prev) => (prev === tabId ? null : tabId));
  };

  return (
    <section
      aria-label="Personalized health report"
      className={`rounded-[20px] border p-5 sm:p-6 shadow-xs space-y-4 ${style.border}`}
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-2">
          <span className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-extrabold uppercase tracking-wide ${style.badge}`}>
            <Icon className="h-3.5 w-3.5" aria-hidden="true" />
            {report.verdict}
          </span>
          <span className="text-xs font-semibold text-[#4A554D]">
            {isPersonalized ? 'Personalized Health Report' : 'General Report (personal conditions off)'}
          </span>
        </div>
        <div className="flex items-center gap-2">
          {typeof onTogglePersonalized === 'function' && (
            <button
              type="button"
              disabled={toggling}
              onClick={() => onTogglePersonalized(!isPersonalized)}
              className="rounded-full border border-[#D5DBD0] bg-white px-2.5 py-1 text-[11px] font-semibold text-[#151B16] hover:border-[#0F7657] hover:text-[#0F7657] disabled:opacity-50"
            >
              {toggling
                ? 'Updating...'
                : isPersonalized
                  ? 'Switch to General'
                  : 'Apply My Conditions'}
            </button>
          )}
          <span className="rounded-full bg-white/90 px-2.5 py-0.5 text-[11px] font-semibold text-[#5A655D] border border-[#E2E6DE]">
            {report.source?.startsWith('gemini') ? 'Gemini AI + Rules' : 'Deterministic Rules'}
          </span>
        </div>
      </div>

      <h2 className="text-base sm:text-lg font-extrabold tracking-tight text-[#151B16]">
        {report.headline}
      </h2>

      {/* Three interactive guidance action buttons */}
      <div className="grid gap-2 sm:grid-cols-3">
        <button
          type="button"
          onClick={() => toggleTab('portion')}
          aria-expanded={activeTab === 'portion'}
          className={`flex items-center justify-center gap-1.5 rounded-xl border px-3 py-2.5 text-xs font-bold min-h-[42px] transition ${
            activeTab === 'portion'
              ? 'bg-[#151B16] text-white border-[#151B16]'
              : 'bg-white/95 text-[#151B16] border-[#D5DBD0] hover:border-[#0F7657]'
          }`}
        >
          <Scale className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
          How much can I eat?
        </button>

        <button
          type="button"
          onClick={() => toggleTab('compensate')}
          aria-expanded={activeTab === 'compensate'}
          className={`flex items-center justify-center gap-1.5 rounded-xl border px-3 py-2.5 text-xs font-bold min-h-[42px] transition ${
            activeTab === 'compensate'
              ? 'bg-[#151B16] text-white border-[#151B16]'
              : 'bg-white/95 text-[#151B16] border-[#D5DBD0] hover:border-[#0F7657]'
          }`}
        >
          <Activity className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
          How to compensate?
        </button>

        <button
          type="button"
          onClick={() => toggleTab('swaps')}
          aria-expanded={activeTab === 'swaps'}
          className={`flex items-center justify-center gap-1.5 rounded-xl border px-3 py-2.5 text-xs font-bold min-h-[42px] transition ${
            activeTab === 'swaps'
              ? 'bg-[#0F7657] text-white border-[#0F7657]'
              : 'bg-white/95 text-[#151B16] border-[#D5DBD0] hover:border-[#0F7657]'
          }`}
        >
          <Repeat2 className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
          What else can I eat?
        </button>
      </div>

      {/* Expandable panel: How much */}
      {activeTab === 'portion' && (
        <div className="rounded-2xl bg-white/95 p-4 border border-[#E2E6DE] text-sm text-[#151B16] space-y-1.5 animate-fade-up">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <p className="font-bold">Safe Serving Guidance</p>
            {report.safe_serving_grams !== null && report.safe_serving_grams !== undefined && (
              <span
                className={`rounded-full px-2.5 py-0.5 font-mono text-xs font-bold tabular-nums ${
                  report.safe_serving_grams === 0
                    ? 'bg-[#FEF2F2] text-[#B91C1C] border border-[#FECACA]'
                    : 'bg-[#EEF1EB] text-[#151B16]'
                }`}
              >
                Max {report.safe_serving_grams}g / day
              </span>
            )}
          </div>
          {report.portion_equivalent && (
            <p className="text-xs font-semibold text-[#0F7657]">{report.portion_equivalent}</p>
          )}
          <p className="text-xs sm:text-sm text-[#4A554D] leading-relaxed">
            {report.safe_serving_advice}
          </p>
        </div>
      )}

      {/* Expandable panel: How to compensate */}
      {activeTab === 'compensate' && (
        <div
          className={`rounded-2xl p-4 border text-xs sm:text-sm space-y-2 animate-fade-up ${
            report.can_compensate === false
              ? 'bg-[#FEF2F2] border-[#FECACA] text-[#991B1B]'
              : 'bg-white/95 border-[#E2E6DE] text-[#151B16]'
          }`}
        >
          <p className="flex items-center gap-1.5 font-bold">
            {report.can_compensate === false ? (
              <AlertTriangle className="h-4 w-4 shrink-0 text-[#B91C1C]" aria-hidden="true" />
            ) : (
              <Activity className="h-4 w-4 shrink-0 text-[#0F7657]" aria-hidden="true" />
            )}
            {report.can_compensate === false
              ? 'Cannot compensate for this trigger'
              : 'If you eat this, how to balance it'}
          </p>
          <ul className="space-y-1.5">
            {(report.compensation_tips || []).map((tip, idx) => (
              <li key={idx} className="flex items-start gap-2">
                <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-current opacity-60" />
                <span className="leading-relaxed">{tip}</span>
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* Expandable panel: What else can I eat + Shopping links */}
      {activeTab === 'swaps' && (
        <div className="rounded-2xl bg-white/95 p-4 border border-[#E2E6DE] space-y-3 animate-fade-up">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <p className="font-bold text-sm text-[#151B16]">Recommended Better Swaps</p>
            <span className="text-[11px] text-[#5A655D]">
              Links open live search (availability depends on location)
            </span>
          </div>
          {report.recommended_swaps?.length > 0 ? (
            <ul className="space-y-2.5">
              {report.recommended_swaps.map((swap) => (
                <li
                  key={swap.name}
                  className="rounded-xl border border-[#E2E6DE] bg-[#F6F7F4]/70 p-3"
                >
                  <p className="text-sm font-bold text-[#151B16]">{swap.name}</p>
                  <p className="mt-0.5 text-xs text-[#5A655D]">{swap.reason}</p>
                  <ShoppingLinks links={swap.links} query={swap.name} />
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-xs text-[#5A655D]">{report.better_alternative_tip}</p>
          )}
        </div>
      )}

      {report.condition_impacts?.length > 0 && (
        <ul className="space-y-1.5 text-xs sm:text-sm text-[#151B16]">
          {report.condition_impacts.map((impact, idx) => (
            <li key={idx} className="flex items-start gap-2.5">
              <span className="mt-2 h-1.5 w-1.5 shrink-0 rounded-full bg-[#151B16]/50" />
              <span className="leading-relaxed">{impact}</span>
            </li>
          ))}
        </ul>
      )}

      <div className="grid sm:grid-cols-2 gap-3 pt-1">
        {report.gym_fitness_fit && (
          <div className="flex items-start gap-2 rounded-xl bg-white/80 border border-[#E2E6DE] p-3 text-xs text-[#313A33]">
            <Dumbbell className="h-4 w-4 shrink-0 mt-0.5 text-[#0F7657]" aria-hidden="true" />
            <p>
              <strong className="text-[#151B16]">{isPersonalized ? 'Fitness Fit:' : 'Nutrition Summary:'}</strong>{' '}
              {report.gym_fitness_fit}
            </p>
          </div>
        )}

        {report.better_alternative_tip && (
          <div className="flex items-start gap-2 rounded-xl bg-white/80 border border-[#E2E6DE] p-3 text-xs text-[#313A33]">
            <Lightbulb className="h-4 w-4 shrink-0 mt-0.5 text-[#B45309]" aria-hidden="true" />
            <p>
              <strong className="text-[#151B16]">Swap Tip:</strong> {report.better_alternative_tip}
            </p>
          </div>
        )}
      </div>

      {familyVerdicts?.length > 0 && (
        <div className="border-t border-[#E2E6DE] pt-3.5">
          <p className="flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wider text-[#5A655D] mb-2">
            <Users className="h-3.5 w-3.5" aria-hidden="true" />
            Household Verdicts
          </p>
          <div className="grid gap-2 sm:grid-cols-2">
            {familyVerdicts.map((fv) => {
              const fStyle = VERDICT_STYLES[fv.verdict] || VERDICT_STYLES.Limit;
              return (
                <div
                  key={fv.profile_id}
                  className="flex items-start justify-between gap-2 rounded-xl border border-[#E2E6DE] bg-white/90 px-3 py-2.5 text-xs"
                >
                  <div className="min-w-0">
                    <p className="font-bold text-[#151B16] truncate">
                      {fv.name}{' '}
                      <span className="font-normal text-[#5A655D]">({fv.relationship_label})</span>
                    </p>
                    <p className="mt-0.5 text-[11px] text-[#5A655D] line-clamp-1">
                      {fv.top_reason || fv.headline}
                    </p>
                  </div>
                  <span className={`shrink-0 rounded-full border px-2 py-0.5 text-[10px] font-bold uppercase ${fStyle.pill}`}>
                    {fv.verdict}
                  </span>
                </div>
              );
            })}
          </div>
        </div>
      )}
    </section>
  );
}
