import { Info } from 'lucide-react';

export default function DisclaimerBanner({ text }) {
  return (
    <div
      role="note"
      aria-label="Medical disclaimer"
      className="flex items-start gap-2.5 rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-xs sm:text-sm text-amber-900"
    >
      <Info className="h-4 w-4 shrink-0 mt-0.5 text-amber-700" aria-hidden="true" />
      <p>
        <strong>Informational only, not medical advice.</strong>{' '}
        {text || 'Always check physical packaging for severe allergies or medical dietary needs.'}
      </p>
    </div>
  );
}
