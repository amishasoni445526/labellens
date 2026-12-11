import { useState } from 'react';
import { CheckCircle2, HeartPulse } from 'lucide-react';
import { useAuth } from '../api/AuthContext';
import { extractApiError } from '../api/client';
import { FITNESS_GOALS, GENDERS, MEDICAL_CONDITIONS } from '../constants/healthOptions';

export default function ProfilePage() {
  const { user, updateProfile } = useAuth();
  const [username, setUsername] = useState(user?.username || '');
  const [gender, setGender] = useState(user?.gender || 'prefer_not_to_say');
  const [weightKg, setWeightKg] = useState(user?.weight_kg ?? '');
  const [heightCm, setHeightCm] = useState(user?.height_cm ?? '');
  const [fitnessGoal, setFitnessGoal] = useState(user?.fitness_goal || 'general_wellness');
  const [conditions, setConditions] = useState(user?.medical_conditions || []);
  const [customNotes, setCustomNotes] = useState(user?.custom_health_notes || '');
  const [saving, setSaving] = useState(false);
  const [savedMsg, setSavedMsg] = useState('');
  const [error, setError] = useState('');

  function toggleCondition(cond) {
    setConditions((prev) =>
      prev.includes(cond) ? prev.filter((c) => c !== cond) : [...prev, cond]
    );
  }

  async function handleSave(e) {
    e.preventDefault();
    setSaving(true);
    setSavedMsg('');
    setError('');
    try {
      await updateProfile({
        username: username.trim() || null,
        gender,
        weight_kg: weightKg ? Number(weightKg) : null,
        height_cm: heightCm ? Number(heightCm) : null,
        fitness_goal: fitnessGoal,
        medical_conditions: conditions,
        custom_health_notes: customNotes.trim(),
      });
      setSavedMsg('Profile updated! Future scans will use your updated health conditions and goals.');
    } catch (err) {
      setError(extractApiError(err, 'Could not update profile.'));
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="mx-auto max-w-2xl px-4 py-6 space-y-5">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Your Health &amp; Fitness Profile</h1>
          <p className="text-sm text-slate-600">{user?.email}</p>
        </div>
        {user?.bmi && (
          <div className="rounded-xl border border-emerald-200 bg-emerald-50 px-3.5 py-2 text-center">
            <p className="text-[11px] font-semibold uppercase text-emerald-700">BMI</p>
            <p className="text-lg font-extrabold text-emerald-900">{user.bmi}</p>
          </div>
        )}
      </div>

      <form onSubmit={handleSave} className="space-y-4 rounded-2xl border border-slate-200 bg-white p-6 shadow-xs">
        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label htmlFor="prof-username" className="block text-xs font-semibold text-slate-700">
              Username
            </label>
            <input
              id="prof-username"
              type="text"
              minLength={3}
              maxLength={30}
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              placeholder="Choose a username"
              className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label htmlFor="prof-gender" className="block text-xs font-semibold text-slate-700">
              Gender
            </label>
            <select
              id="prof-gender"
              value={gender}
              onChange={(e) => setGender(e.target.value)}
              className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
            >
              {GENDERS.map((g) => (
                <option key={g.value} value={g.value}>{g.label}</option>
              ))}
            </select>
          </div>
        </div>

        <div className="grid gap-4 sm:grid-cols-3">
          <div>
            <label htmlFor="prof-weight" className="block text-xs font-semibold text-slate-700">
              Weight (kg)
            </label>
            <input
              id="prof-weight"
              type="number"
              min="20"
              max="350"
              step="0.5"
              value={weightKg}
              onChange={(e) => setWeightKg(e.target.value)}
              className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label htmlFor="prof-height" className="block text-xs font-semibold text-slate-700">
              Height (cm)
            </label>
            <input
              id="prof-height"
              type="number"
              min="80"
              max="260"
              step="0.5"
              value={heightCm}
              onChange={(e) => setHeightCm(e.target.value)}
              className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label htmlFor="prof-goal" className="block text-xs font-semibold text-slate-700">
              Fitness Goal
            </label>
            <select
              id="prof-goal"
              value={fitnessGoal}
              onChange={(e) => setFitnessGoal(e.target.value)}
              className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
            >
              {FITNESS_GOALS.map((g) => (
                <option key={g.value} value={g.value}>{g.label}</option>
              ))}
            </select>
          </div>
        </div>

        <div>
          <span className="flex items-center gap-1.5 text-xs font-semibold text-slate-700">
            <HeartPulse className="h-4 w-4 text-rose-500" aria-hidden="true" />
            Medical Conditions
          </span>
          <div className="mt-2 flex flex-wrap gap-1.5">
            {MEDICAL_CONDITIONS.map((cond) => {
              const active = conditions.includes(cond);
              return (
                <button
                  key={cond}
                  type="button"
                  onClick={() => toggleCondition(cond)}
                  className={`rounded-full border px-3 py-1 text-xs font-medium transition ${
                    active
                      ? 'border-emerald-600 bg-emerald-50 text-emerald-800'
                      : 'border-slate-200 bg-white text-slate-600 hover:bg-slate-50'
                  }`}
                >
                  {cond}
                </button>
              );
            })}
          </div>
        </div>

        <div>
          <label htmlFor="prof-notes" className="block text-xs font-semibold text-slate-700">
            Custom Health / Gym Notes
          </label>
          <input
            id="prof-notes"
            type="text"
            value={customNotes}
            onChange={(e) => setCustomNotes(e.target.value)}
            placeholder="e.g. Bulking 2800 kcal, post-workout snack, low-GI diet..."
            className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
          />
        </div>

        {error && (
          <div role="alert" className="rounded-xl border border-rose-200 bg-rose-50 p-3 text-xs text-rose-800">
            {error}
          </div>
        )}
        {savedMsg && (
          <div className="flex items-center gap-2 rounded-xl border border-emerald-200 bg-emerald-50 p-3 text-xs text-emerald-800">
            <CheckCircle2 className="h-4 w-4 shrink-0" aria-hidden="true" />
            {savedMsg}
          </div>
        )}

        <button
          type="submit"
          disabled={saving}
          className="w-full rounded-xl bg-emerald-600 py-2.5 text-sm font-semibold text-white hover:bg-emerald-700 disabled:opacity-60"
        >
          {saving ? 'Saving...' : 'Save Health Profile'}
        </button>
      </form>
    </div>
  );
}
