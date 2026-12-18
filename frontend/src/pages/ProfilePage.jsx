import { useEffect, useState } from 'react';
import {
  CheckCircle2,
  HeartPulse,
  Leaf,
  Ban,
  Users,
  Plus,
  Trash2,
  X,
} from 'lucide-react';
import { useAuth } from '../api/AuthContext';
import { apiClient, extractApiError } from '../api/client';
import {
  DIETARY_PREFERENCES,
  FITNESS_GOALS,
  GENDERS,
  MEDICAL_CONDITIONS,
} from '../constants/healthOptions';

export default function ProfilePage() {
  const { user, updateProfile } = useAuth();
  const [username, setUsername] = useState(user?.username || '');
  const [gender, setGender] = useState(user?.gender || 'prefer_not_to_say');
  const [weightKg, setWeightKg] = useState(user?.weight_kg ?? '');
  const [heightCm, setHeightCm] = useState(user?.height_cm ?? '');
  const [fitnessGoal, setFitnessGoal] = useState(user?.fitness_goal || 'general_wellness');
  const [conditions, setConditions] = useState(user?.medical_conditions || []);
  const [dietPrefs, setDietPrefs] = useState(user?.dietary_preferences || []);
  const [avoidList, setAvoidList] = useState(user?.custom_avoid_ingredients || []);
  const [avoidInput, setAvoidInput] = useState('');
  const [customNotes, setCustomNotes] = useState(user?.custom_health_notes || '');
  const [saving, setSaving] = useState(false);
  const [savedMsg, setSavedMsg] = useState('');
  const [error, setError] = useState('');

  // Family Profiles
  const [family, setFamily] = useState([]);
  const [showFamilyForm, setShowFamilyForm] = useState(false);
  const [fpForm, setFpForm] = useState({
    name: '',
    relationship_label: 'Parent',
    medical_conditions: [],
    dietary_preferences: [],
  });

  useEffect(() => {
    let active = true;
    apiClient
      .get('/auth/family-profiles')
      .then((res) => {
        if (active) setFamily(res.data || []);
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, []);

  function toggleItem(list, setList, value) {
    setList((prev) => (prev.includes(value) ? prev.filter((x) => x !== value) : [...prev, value]));
  }

  function addAvoidTerm(e) {
    if (e) e.preventDefault();
    const cleaned = avoidInput.trim();
    if (!cleaned) return;
    if (!avoidList.some((x) => x.toLowerCase() === cleaned.toLowerCase())) {
      setAvoidList((prev) => [...prev, cleaned]);
    }
    setAvoidInput('');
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
        dietary_preferences: dietPrefs,
        custom_avoid_ingredients: avoidList,
        custom_health_notes: customNotes.trim(),
      });
      setSavedMsg('Profile saved! New scans and Re-analyze will use these preferences.');
    } catch (err) {
      setError(extractApiError(err, 'Could not update profile.'));
    } finally {
      setSaving(false);
    }
  }

  async function handleCreateFamily(e) {
    e.preventDefault();
    if (!fpForm.name.trim()) return;
    try {
      const res = await apiClient.post('/auth/family-profiles', fpForm);
      setFamily((prev) => [...prev, res.data]);
      setFpForm({ name: '', relationship_label: 'Parent', medical_conditions: [], dietary_preferences: [] });
      setShowFamilyForm(false);
    } catch (err) {
      setError(extractApiError(err, 'Could not add family profile.'));
    }
  }

  async function handleDeleteFamily(id) {
    try {
      await apiClient.delete(`/auth/family-profiles/${id}`);
      setFamily((prev) => prev.filter((fp) => fp.id !== id));
    } catch (err) {
      setError(extractApiError(err, 'Could not delete family profile.'));
    }
  }

  const budget = user?.daily_budget || {};

  return (
    <div className="mx-auto max-w-3xl px-4 py-6 sm:py-8 space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-extrabold tracking-tight text-[#151B16]">Health &amp; Household Profile</h1>
          <p className="text-sm text-[#5A655D]">{user?.email}</p>
        </div>
        {user?.bmi && (
          <div className="rounded-2xl border border-[#B7DFCE] bg-[#E8F5EF] px-4 py-2 text-center">
            <p className="text-[10px] font-bold uppercase tracking-wider text-[#0F7657]">BMI</p>
            <p className="font-mono text-xl font-extrabold text-[#151B16] tabular-nums">{user.bmi}</p>
          </div>
        )}
      </div>

      {/* Computed Daily Budget Snapshot */}
      {budget.calories_kcal && (
        <section className="lab-card-soft p-4 grid grid-cols-3 sm:grid-cols-6 gap-3 text-center">
          {[
            ['Calories', `${budget.calories_kcal}`, 'kcal'],
            ['Protein', `${budget.protein_g}`, 'g'],
            ['Sugar Max', `${budget.sugars_g}`, 'g'],
            ['Sodium Max', `${budget.sodium_mg}`, 'mg'],
            ['Sat Fat', `${budget.sat_fat_g}`, 'g'],
            ['Fibre', `${budget.fibre_g}`, 'g'],
          ].map(([label, val, unit]) => (
            <div key={label}>
              <p className="text-[10px] font-bold uppercase text-[#5A655D]">{label}</p>
              <p className="font-mono text-sm font-extrabold text-[#151B16] tabular-nums">
                {val} <span className="text-[10px] font-medium text-[#5A655D]">{unit}</span>
              </p>
            </div>
          ))}
        </section>
      )}

      <form onSubmit={handleSave} className="lab-card p-5 sm:p-6 space-y-5">
        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label htmlFor="prof-username" className="block text-xs font-bold text-[#151B16] mb-1">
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
              className="input-lab"
            />
          </div>
          <div>
            <label htmlFor="prof-gender" className="block text-xs font-bold text-[#151B16] mb-1">
              Gender
            </label>
            <select
              id="prof-gender"
              value={gender}
              onChange={(e) => setGender(e.target.value)}
              className="input-lab"
            >
              {GENDERS.map((g) => (
                <option key={g.value} value={g.value}>{g.label}</option>
              ))}
            </select>
          </div>
        </div>

        <div className="grid gap-4 sm:grid-cols-3">
          <div>
            <label htmlFor="prof-weight" className="block text-xs font-bold text-[#151B16] mb-1">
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
              className="input-lab font-mono"
            />
          </div>
          <div>
            <label htmlFor="prof-height" className="block text-xs font-bold text-[#151B16] mb-1">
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
              className="input-lab font-mono"
            />
          </div>
          <div>
            <label htmlFor="prof-goal" className="block text-xs font-bold text-[#151B16] mb-1">
              Fitness Goal
            </label>
            <select
              id="prof-goal"
              value={fitnessGoal}
              onChange={(e) => setFitnessGoal(e.target.value)}
              className="input-lab"
            >
              {FITNESS_GOALS.map((g) => (
                <option key={g.value} value={g.value}>{g.label}</option>
              ))}
            </select>
          </div>
        </div>

        {/* Medical Conditions */}
        <div>
          <span className="flex items-center gap-1.5 text-xs font-bold text-[#151B16] mb-2">
            <HeartPulse className="h-4 w-4 text-[#B91C1C]" aria-hidden="true" />
            Medical Conditions
          </span>
          <div className="flex flex-wrap gap-1.5">
            {MEDICAL_CONDITIONS.map((cond) => {
              const active = conditions.includes(cond);
              return (
                <button
                  key={cond}
                  type="button"
                  onClick={() => toggleItem(conditions, setConditions, cond)}
                  className={`rounded-full border px-3 py-1.5 text-xs font-semibold transition ${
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

        {/* Dietary Preferences */}
        <div>
          <span className="flex items-center gap-1.5 text-xs font-bold text-[#151B16] mb-2">
            <Leaf className="h-4 w-4 text-[#0F7657]" aria-hidden="true" />
            Dietary Preferences
          </span>
          <div className="flex flex-wrap gap-1.5">
            {DIETARY_PREFERENCES.map((pref) => {
              const active = dietPrefs.includes(pref.value);
              return (
                <button
                  key={pref.value}
                  type="button"
                  onClick={() => toggleItem(dietPrefs, setDietPrefs, pref.value)}
                  className={`rounded-full border px-3 py-1.5 text-xs font-semibold transition ${
                    active
                      ? 'border-[#0F7657] bg-[#0F7657] text-white'
                      : 'border-[#DCE1D7] bg-white text-[#5A655D] hover:bg-[#F6F7F4]'
                  }`}
                >
                  {pref.label}
                </button>
              );
            })}
          </div>
        </div>

        {/* Custom Avoid Ingredients */}
        <div className="space-y-2">
          <span className="flex items-center gap-1.5 text-xs font-bold text-[#151B16]">
            <Ban className="h-4 w-4 text-[#B45309]" aria-hidden="true" />
            Custom Avoid Ingredients
          </span>
          <div className="flex gap-2">
            <input
              type="text"
              value={avoidInput}
              onChange={(e) => setAvoidInput(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter') {
                  e.preventDefault();
                  addAvoidTerm();
                }
              }}
              placeholder="e.g. aspartame, msg, high fructose corn syrup"
              className="input-lab flex-1"
            />
            <button type="button" onClick={addAvoidTerm} className="btn-secondary px-4 text-xs">
              Add
            </button>
          </div>
          {avoidList.length > 0 && (
            <div className="flex flex-wrap gap-1.5">
              {avoidList.map((term) => (
                <span
                  key={term}
                  className="inline-flex items-center gap-1 rounded-full border border-[#FDE68A] bg-[#FFFBEB] px-3 py-1 text-xs font-semibold text-[#92400E]"
                >
                  {term}
                  <button
                    type="button"
                    aria-label={`Remove ${term}`}
                    onClick={() => setAvoidList((prev) => prev.filter((x) => x !== term))}
                  >
                    <X className="h-3 w-3" aria-hidden="true" />
                  </button>
                </span>
              ))}
            </div>
          )}
        </div>

        <div>
          <label htmlFor="prof-notes" className="block text-xs font-bold text-[#151B16] mb-1">
            Custom Health / Gym Notes
          </label>
          <input
            id="prof-notes"
            type="text"
            value={customNotes}
            onChange={(e) => setCustomNotes(e.target.value)}
            placeholder="e.g. Lean bulk 2600 kcal, post-workout meals, low-GI snacks..."
            className="input-lab"
          />
        </div>

        {error && (
          <div role="alert" className="rounded-xl border border-[#FECACA] bg-[#FEF2F2] p-3 text-xs text-[#991B1B]">
            {error}
          </div>
        )}
        {savedMsg && (
          <div className="flex items-center gap-2 rounded-xl border border-[#BBF7D0] bg-[#ECFDF3] p-3 text-xs font-semibold text-[#15803D]">
            <CheckCircle2 className="h-4 w-4 shrink-0" aria-hidden="true" />
            {savedMsg}
          </div>
        )}

        <button type="submit" disabled={saving} className="btn-primary w-full text-sm">
          {saving ? 'Saving...' : 'Save Health Profile'}
        </button>
      </form>

      {/* Household / Family Profiles */}
      <section className="lab-card p-5 sm:p-6 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="flex items-center gap-2 text-base font-bold text-[#151B16]">
              <Users className="h-4.5 w-4.5 text-[#0F7657]" aria-hidden="true" />
              Family Profiles ({family.length})
            </h2>
            <p className="text-xs text-[#5A655D]">
              Every scan automatically evaluates verdicts for everyone in your household.
            </p>
          </div>
          <button
            type="button"
            onClick={() => setShowFamilyForm((v) => !v)}
            className="btn-secondary inline-flex items-center gap-1.5 px-3.5 text-xs min-h-[38px]"
          >
            <Plus className="h-3.5 w-3.5" aria-hidden="true" />
            Add Member
          </button>
        </div>

        {showFamilyForm && (
          <form onSubmit={handleCreateFamily} className="rounded-2xl border border-[#E2E6DE] bg-[#F6F7F4] p-4 space-y-3">
            <div className="grid sm:grid-cols-2 gap-3">
              <input
                type="text"
                required
                placeholder="Name (e.g. Mom, Aarav)"
                value={fpForm.name}
                onChange={(e) => setFpForm((f) => ({ ...f, name: e.target.value }))}
                className="input-lab"
              />
              <input
                type="text"
                placeholder="Relation (e.g. Mother, Child)"
                value={fpForm.relationship_label}
                onChange={(e) => setFpForm((f) => ({ ...f, relationship_label: e.target.value }))}
                className="input-lab"
              />
            </div>
            <div className="flex flex-wrap gap-1.5">
              {MEDICAL_CONDITIONS.slice(0, 6).map((c) => {
                const active = fpForm.medical_conditions.includes(c);
                return (
                  <button
                    key={c}
                    type="button"
                    onClick={() =>
                      setFpForm((f) => ({
                        ...f,
                        medical_conditions: active
                          ? f.medical_conditions.filter((x) => x !== c)
                          : [...f.medical_conditions, c],
                      }))
                    }
                    className={`rounded-full border px-2.5 py-1 text-[11px] font-semibold ${
                      active ? 'bg-[#E8F5EF] border-[#0F7657] text-[#0F7657]' : 'bg-white border-[#DCE1D7] text-[#5A655D]'
                    }`}
                  >
                    {c}
                  </button>
                );
              })}
            </div>
            <div className="flex justify-end gap-2">
              <button type="button" onClick={() => setShowFamilyForm(false)} className="btn-secondary px-3 text-xs min-h-[36px]">
                Cancel
              </button>
              <button type="submit" className="btn-primary px-4 text-xs min-h-[36px]">
                Save Member
              </button>
            </div>
          </form>
        )}

        {family.length === 0 ? (
          <p className="text-xs text-[#5A655D]">No family profiles added yet.</p>
        ) : (
          <ul className="space-y-2">
            {family.map((fp) => (
              <li key={fp.id} className="flex items-center justify-between gap-3 rounded-xl border border-[#E2E6DE] bg-[#F6F7F4]/60 px-4 py-3">
                <div className="min-w-0">
                  <p className="text-sm font-bold text-[#151B16]">
                    {fp.name} <span className="font-normal text-[#5A655D]">· {fp.relationship_label}</span>
                  </p>
                  <p className="text-[11px] text-[#5A655D] truncate">
                    {fp.medical_conditions?.length ? fp.medical_conditions.join(', ') : 'General wellness'}
                  </p>
                </div>
                <button
                  type="button"
                  onClick={() => handleDeleteFamily(fp.id)}
                  aria-label={`Remove ${fp.name}`}
                  className="rounded-lg p-1.5 text-[#8A948C] hover:bg-[#FEF2F2] hover:text-[#B91C1C]"
                >
                  <Trash2 className="h-4 w-4" aria-hidden="true" />
                </button>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}
