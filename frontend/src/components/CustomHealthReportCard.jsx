import { HeartPulse, ShieldAlert, CheckCircle2, Dumbbell, Lightbulb } from 'lucide-react';

const VERDICT_STYLES = {
  Safe: {
    border: 'border-emerald-200 bg-emerald-50/70',
    badge: 'bg-emerald-600 text-white',
    icon: CheckCircle2,
  },
  Limit: {
    border: 'border-amber-200 bg-amber-50/70',
    badge: 'bg-amber-500 text-white',
    icon: HeartPulse,
  },
  Avoid: {
    border: 'border-rose-300 bg-rose-50',
    badge: 'bg-rose-600 text-white',
    icon: ShieldAlert,
  },
};

export default function CustomHealthReportCard({ report }) {
  if (!report) return null;
  const style = VERDICT_STYLES[report.verdict] || VERDICT_STYLES.Limit;
  const Icon = style.icon;

  return (
    <section
      aria-label="Personalized health report"
      className={`rounded-2xl border p-5 shadow-xs space-y-3 ${style.border}`}
    >
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div className="flex items-center gap-2.5">
          <span className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-extrabold uppercase ${style.badge}`}>
            <Icon className="h-3.5 w-3.5" aria-hidden="true" />
            {report.verdict}
          </span>
          <span className="text-xs font-medium text-slate-600">
            Personalized Health &amp; Fitness Report
          </span>
        </div>
        <span className="rounded-full bg-white/80 px-2.5 py-0.5 text-[11px] font-medium text-slate-600 border border-slate-200">
          {report.source === 'gemini_2.5_flash' ? 'Gemini 2.5 Flash + Rules' : 'Clinical Rules'}
        </span>
      </div>

      <h2 className="text-base sm:text-lg font-bold text-slate-900">{report.headline}</h2>

      <div className="rounded-xl bg-white/90 p-3.5 border border-slate-200/80 text-sm text-slate-800">
        <p className="font-semibold text-slate-900">
          Safe Serving Guidance
          {report.safe_serving_grams !== null && report.safe_serving_grams !== undefined
            ? ` (${report.safe_serving_grams}g max)`
            : ''}
        </p>
        <p className="mt-1 text-xs sm:text-sm text-slate-700">{report.safe_serving_advice}</p>
      </div>

      {report.condition_impacts?.length > 0 && (
        <ul className="space-y-1.5 text-xs sm:text-sm text-slate-800">
          {report.condition_impacts.map((impact, idx) => (
            <li key={idx} className="flex items-start gap-2">
              <span className="mt-1 h-1.5 w-1.5 shrink-0 rounded-full bg-slate-500" />
              <span>{impact}</span>
            </li>
          ))}
        </ul>
      )}

      {report.gym_fitness_fit && (
        <div className="flex items-start gap-2 text-xs sm:text-sm text-slate-700">
          <Dumbbell className="h-4 w-4 shrink-0 mt-0.5 text-indigo-600" aria-hidden="true" />
          <p>
            <strong>Fitness Fit:</strong> {report.gym_fitness_fit}
          </p>
        </div>
      )}

      {report.better_alternative_tip && (
        <div className="flex items-start gap-2 text-xs text-slate-600">
          <Lightbulb className="h-4 w-4 shrink-0 mt-0.5 text-amber-600" aria-hidden="true" />
          <p>
            <strong>Tip:</strong> {report.better_alternative_tip}
          </p>
        </div>
      )}
    </section>
  );
}
