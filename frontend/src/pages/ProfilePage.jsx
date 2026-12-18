import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  CheckCircle2,
  HeartPulse,
  Leaf,
  Ban,
  Users,
  Plus,
  Trash2,
  X,
  Download,
  ShieldAlert,
} from 'lucide-react';
import { useAuth } from '../api/AuthContext';
import { apiClient, extractApiError } from '../api/client';
import {
  ACTIVITY_LEVELS,
  DIETARY_PREFERENCES,
  FAMILY_PRESETS,
  FITNESS_GOALS,
  GENDERS,
  REPORT_LANGUAGES,
  STRESS_LEVELS,
} from '../constants/healthOptions';
import MedicalConditionPicker from '../components/MedicalConditionPicker';
import { computeLiveBmi } from '../utils/dateAndScore';

export default function ProfilePage() {
  const { user, updateProfile, logout } = useAuth();
  const navigate = useNavigate();

  const [username, setUsername] = useState(user?.username || '');
  const [gender, setGender] = useState(user?.gender || 'prefer_not_to_say');
  const [age, setAge] = useState(user?.age ?? '');
  const [weightKg, setWeightKg] = useState(user?.weight_kg ?? '');
  const [heightCm, setHeightCm] = useState(user?.height_cm ?? '');
  const [targetWeightKg, setTargetWeightKg] = useState(user?.target_weight_kg ?? '');
  const [activityLevel, setActivityLevel] = useState(user?.activity_level || 'lightly_active');
  const [fitnessGoal, setFitnessGoal] = useState(user?.fitness_goal || 'general_wellness');
  const [dailyCalOverride, setDailyCalOverride] = useState(user?.daily_calorie_override ?? '');
  const [stressLevel, setStressLevel] = useState(user?.stress_level || 'moderate');
  const [sleepHours, setSleepHours] = useState(user?.sleep_hours ?? '');
  const [waterTargetL, setWaterTargetL] = useState(user?.water_target_l ?? '');
  const [medications, setMedications] = useState(user?.medications || '');
  const [preferredLanguage, setPreferredLanguage] = useState(user?.preferred_language || 'en');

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
    age: '',
    weight_kg: '',
    height_cm: '',
    medications: '',
    medical_conditions: [],
    dietary_preferences: [],
  });

  const liveBmi = computeLiveBmi(weightKg, heightCm);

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

  function toggleItem(setList, value) {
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
        age: age !== '' ? Number(age) : null,
        weight_kg: weightKg !== '' ? Number(weightKg) : null,
        height_cm: heightCm !== '' ? Number(heightCm) : null,
        target_weight_kg: targetWeightKg !== '' ? Number(targetWeightKg) : null,
        activity_level: activityLevel,
        fitness_goal: fitnessGoal,
        daily_calorie_override: dailyCalOverride !== '' ? Number(dailyCalOverride) : null,
        stress_level: stressLevel,
        sleep_hours: sleepHours !== '' ? Number(sleepHours) : null,
        water_target_l: waterTargetL !== '' ? Number(waterTargetL) : null,
        medications: medications.trim(),
        preferred_language: preferredLanguage,
        medical_conditions: conditions,
        dietary_preferences: dietPrefs,
        custom_avoid_ingredients: avoidList,
        custom_health_notes: customNotes.trim(),
      });
      setSavedMsg('Profile saved! New scans and Re-analyze will use these updated details.');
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
      const payload = {
        ...fpForm,
        age: fpForm.age !== '' ? Number(fpForm.age) : null,
        weight_kg: fpForm.weight_kg !== '' ? Number(fpForm.weight_kg) : null,
        height_cm: fpForm.height_cm !== '' ? Number(fpForm.height_cm) : null,
      };
      const res = await apiClient.post('/auth/family-profiles', payload);
      setFamily((prev) => [...prev, res.data]);
      setFpForm({
        name: '', relationship_label: 'Parent', age: '', weight_kg: '', height_cm: '',
        medications: '', medical_conditions: [], dietary_preferences: [],
      });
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

  async function handleExportJson() {
    try {
      const res = await apiClient.get('/auth/export');
      const blob = new Blob([JSON.stringify(res.data, null, 2)], { type: 'application/json' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = 'labellens-account-data.json';
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError(extractApiError(err, 'Could not export data.'));
    }
  }

  async function handleDeleteAccount() {
    if (!window.confirm('Permanently delete your LabelLens account, scans, logs, and family profiles?')) return;
    try {
      await apiClient.delete('/auth/me');
      await logout().catch(() => {});
      navigate('/auth');
    } catch (err) {
      setError(extractApiError(err, 'Could not delete account.'));
    }
  }

  const budget = user?.daily_budget || {};

  return (
    <div className="mx-auto max-w-4xl px-4 py-6 sm:py-8 space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-extrabold tracking-tight text-[#151B16]">Health &amp; Household Profile</h1>
          <p className="text-sm text-[#5A655D]">{user?.email}</p>
        </div>
        {(liveBmi || user?.bmi) && (
          <div className="rounded-2xl border border-[#B7DFCE] bg-[#E8F5EF] px-4 py-2 text-center">
            <p className="text-[10px] font-bold uppercase tracking-wider text-[#0F7657]">
              {liveBmi !== user?.bmi ? 'Live BMI' : 'BMI'}
            </p>
            <p className="font-mono text-xl font-extrabold text-[#151B16] tabular-nums">
              {liveBmi || user?.bmi}
            </p>
          </div>
        )}
      </div>

      {/* Computed Daily Budget Snapshot */}
      {budget.calories_kcal && (
        <section className="lab-card-soft p-4 grid grid-cols-3 sm:grid-cols-7 gap-3 text-center">
          {[
            ['Calories', `${budget.calories_kcal}`, 'kcal'],
            ['Protein', `${budget.protein_g}`, 'g'],
            ['Sugar Max', `${budget.sugars_g}`, 'g'],
            ['Sodium Max', `${budget.sodium_mg}`, 'mg'],
            ['Sat Fat', `${budget.sat_fat_g}`, 'g'],
            ['Fibre', `${budget.fibre_g}`, 'g'],
            ['Water', `${budget.water_l ?? 2.5}`, 'L'],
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
        <div className="grid gap-4 sm:grid-cols-3">
          <div>
            <label htmlFor="prof-username" className="block text-xs font-bold text-[#151B16] mb-1">Username</label>
            <input id="prof-username" type="text" minLength={3} maxLength={30} value={username} onChange={(e) => setUsername(e.target.value)} className="input-lab" />
          </div>
          <div>
            <label htmlFor="prof-gender" className="block text-xs font-bold text-[#151B16] mb-1">Gender</label>
            <select id="prof-gender" value={gender} onChange={(e) => setGender(e.target.value)} className="input-lab">
              {GENDERS.map((g) => <option key={g.value} value={g.value}>{g.label}</option>)}
            </select>
          </div>
          <div>
            <label htmlFor="prof-lang" className="block text-xs font-bold text-[#151B16] mb-1">Report Language</label>
            <select id="prof-lang" value={preferredLanguage} onChange={(e) => setPreferredLanguage(e.target.value)} className="input-lab">
              {REPORT_LANGUAGES.map((l) => <option key={l.value} value={l.value}>{l.label}</option>)}
            </select>
          </div>
        </div>

        {/* Optional body metrics */}
        <div className="grid gap-3 grid-cols-2 sm:grid-cols-4">
          <div>
            <label htmlFor="prof-age" className="block text-xs font-bold text-[#151B16] mb-1">Age (opt.)</label>
            <input id="prof-age" type="number" min="1" max="120" value={age} onChange={(e) => setAge(e.target.value)} placeholder="28" className="input-lab font-mono" />
          </div>
          <div>
            <label htmlFor="prof-weight" className="block text-xs font-bold text-[#151B16] mb-1">Weight kg (opt.)</label>
            <input id="prof-weight" type="number" min="10" max="350" step="0.5" value={weightKg} onChange={(e) => setWeightKg(e.target.value)} className="input-lab font-mono" />
          </div>
          <div>
            <label htmlFor="prof-height" className="block text-xs font-bold text-[#151B16] mb-1">Height cm (opt.)</label>
            <input id="prof-height" type="number" min="50" max="260" step="0.5" value={heightCm} onChange={(e) => setHeightCm(e.target.value)} className="input-lab font-mono" />
          </div>
          <div>
            <label htmlFor="prof-target-weight" className="block text-xs font-bold text-[#151B16] mb-1">Target kg (opt.)</label>
            <input id="prof-target-weight" type="number" min="10" max="350" step="0.5" value={targetWeightKg} onChange={(e) => setTargetWeightKg(e.target.value)} className="input-lab font-mono" />
          </div>
        </div>

        {/* Goals & Lifestyle */}
        <div className="grid gap-3 sm:grid-cols-3">
          <div>
            <label htmlFor="prof-goal" className="block text-xs font-bold text-[#151B16] mb-1">Fitness Goal</label>
            <select id="prof-goal" value={fitnessGoal} onChange={(e) => setFitnessGoal(e.target.value)} className="input-lab">
              {FITNESS_GOALS.map((g) => <option key={g.value} value={g.value}>{g.label}</option>)}
            </select>
          </div>
          <div>
            <label htmlFor="prof-activity" className="block text-xs font-bold text-[#151B16] mb-1">Activity Level</label>
            <select id="prof-activity" value={activityLevel} onChange={(e) => setActivityLevel(e.target.value)} className="input-lab">
              {ACTIVITY_LEVELS.map((a) => <option key={a.value} value={a.value}>{a.label}</option>)}
            </select>
          </div>
          <div>
            <label htmlFor="prof-cal-override" className="block text-xs font-bold text-[#151B16] mb-1">Custom kcal/day (opt.)</label>
            <input id="prof-cal-override" type="number" min="800" max="8000" value={dailyCalOverride} onChange={(e) => setDailyCalOverride(e.target.value)} placeholder="Auto" className="input-lab font-mono" />
          </div>
        </div>

        <div className="grid gap-3 grid-cols-3">
          <div>
            <label htmlFor="prof-stress" className="block text-xs font-semibold text-[#5A655D] mb-1">Stress Level</label>
            <select id="prof-stress" value={stressLevel} onChange={(e) => setStressLevel(e.target.value)} className="input-lab">
              {STRESS_LEVELS.map((s) => <option key={s.value} value={s.value}>{s.label}</option>)}
            </select>
          </div>
          <div>
            <label htmlFor="prof-sleep" className="block text-xs font-semibold text-[#5A655D] mb-1">Sleep (hrs/day)</label>
            <input id="prof-sleep" type="number" min="1" max="16" step="0.5" value={sleepHours} onChange={(e) => setSleepHours(e.target.value)} placeholder="7.5" className="input-lab font-mono" />
          </div>
          <div>
            <label htmlFor="prof-water" className="block text-xs font-semibold text-[#5A655D] mb-1">Water Goal (L)</label>
            <input id="prof-water" type="number" min="0.5" max="10" step="0.1" value={waterTargetL} onChange={(e) => setWaterTargetL(e.target.value)} placeholder="2.5" className="input-lab font-mono" />
          </div>
        </div>

        {/* All 39 Medical Conditions */}
        <div>
          <span className="flex items-center gap-1.5 text-xs font-bold text-[#151B16] mb-2">
            <HeartPulse className="h-4 w-4 text-[#B91C1C]" aria-hidden="true" />
            Medical Conditions, Allergies &amp; Life Stage
          </span>
          <MedicalConditionPicker
            selected={conditions}
            onToggle={(cond) => toggleItem(setConditions, cond)}
          />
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
                  onClick={() => toggleItem(setDietPrefs, pref.value)}
                  className={`rounded-full border px-3 py-1.5 text-xs font-semibold transition ${
                    active ? 'border-[#0F7657] bg-[#0F7657] text-white' : 'border-[#DCE1D7] bg-white text-[#5A655D] hover:bg-[#F6F7F4]'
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
            <button type="button" onClick={addAvoidTerm} className="btn-secondary px-4 text-xs">Add</button>
          </div>
          {avoidList.length > 0 && (
            <div className="flex flex-wrap gap-1.5">
              {avoidList.map((term) => (
                <span key={term} className="inline-flex items-center gap-1 rounded-full border border-[#FDE68A] bg-[#FFFBEB] px-3 py-1 text-xs font-semibold text-[#92400E]">
                  {term}
                  <button type="button" aria-label={`Remove ${term}`} onClick={() => setAvoidList((prev) => prev.filter((x) => x !== term))}>
                    <X className="h-3 w-3" aria-hidden="true" />
                  </button>
                </span>
              ))}
            </div>
          )}
        </div>

        <div className="grid gap-3 sm:grid-cols-2">
          <div>
            <label htmlFor="prof-meds" className="block text-xs font-bold text-[#151B16] mb-1">Current Medications (optional)</label>
            <input id="prof-meds" type="text" value={medications} onChange={(e) => setMedications(e.target.value)} placeholder="e.g. Levothyroxine, Metformin, Warfarin..." className="input-lab" />
          </div>
          <div>
            <label htmlFor="prof-notes" className="block text-xs font-bold text-[#151B16] mb-1">Custom Health / Gym Notes</label>
            <input id="prof-notes" type="text" value={customNotes} onChange={(e) => setCustomNotes(e.target.value)} placeholder="e.g. Lean bulk 2600 kcal, post-workout meals..." className="input-lab" />
          </div>
        </div>

        {error && <div role="alert" className="rounded-xl border border-[#FECACA] bg-[#FEF2F2] p-3 text-xs text-[#991B1B]">{error}</div>}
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

      {/* Household / Family Profiles (now with ALL 39 conditions + presets!) */}
      <section className="lab-card p-5 sm:p-6 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="flex items-center gap-2 text-base font-bold text-[#151B16]">
              <Users className="h-4.5 w-4.5 text-[#0F7657]" aria-hidden="true" />
              Family Profiles ({family.length})
            </h2>
            <p className="text-xs text-[#5A655D]">
              Every scan checks all allergies, celiac, lactose, kids &amp; pregnancy rules for your household.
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
            <div className="flex flex-wrap items-center gap-1.5">
              <span className="text-[11px] font-bold text-[#5A655D] mr-1">Quick Presets:</span>
              {FAMILY_PRESETS.map((preset) => (
                <button
                  key={preset.label}
                  type="button"
                  onClick={() =>
                    setFpForm((f) => ({
                      ...f,
                      relationship_label: preset.relationship_label,
                      medical_conditions: preset.medical_conditions,
                      dietary_preferences: preset.dietary_preferences,
                    }))
                  }
                  className="rounded-full border border-[#B7DFCE] bg-[#E8F5EF] px-2.5 py-0.5 text-[11px] font-semibold text-[#0F7657]"
                >
                  {preset.label}
                </button>
              ))}
            </div>

            <div className="grid sm:grid-cols-4 gap-3">
              <input type="text" required placeholder="Name (e.g. Mom, Aarav)" value={fpForm.name} onChange={(e) => setFpForm((f) => ({ ...f, name: e.target.value }))} className="input-lab sm:col-span-2" />
              <input type="text" placeholder="Relation" value={fpForm.relationship_label} onChange={(e) => setFpForm((f) => ({ ...f, relationship_label: e.target.value }))} className="input-lab" />
              <input type="number" min="1" max="120" placeholder="Age (opt.)" value={fpForm.age} onChange={(e) => setFpForm((f) => ({ ...f, age: e.target.value }))} className="input-lab font-mono" />
            </div>

            <MedicalConditionPicker
              compact
              selected={fpForm.medical_conditions}
              onToggle={(c) =>
                setFpForm((f) => ({
                  ...f,
                  medical_conditions: f.medical_conditions.includes(c)
                    ? f.medical_conditions.filter((x) => x !== c)
                    : [...f.medical_conditions, c],
                }))
              }
            />

            <input
              type="text"
              placeholder="Medications (optional)"
              value={fpForm.medications}
              onChange={(e) => setFpForm((f) => ({ ...f, medications: e.target.value }))}
              className="input-lab text-xs"
            />

            <div className="flex justify-end gap-2">
              <button type="button" onClick={() => setShowFamilyForm(false)} className="btn-secondary px-3 text-xs min-h-[36px]">Cancel</button>
              <button type="submit" className="btn-primary px-4 text-xs min-h-[36px]">Save Member</button>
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
                    {fp.name}{' '}
                    <span className="font-normal text-[#5A655D]">
                      · {fp.relationship_label}{fp.age ? ` (${fp.age}y)` : ''}
                    </span>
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

      {/* Privacy & Data Controls */}
      <section className="lab-card p-5 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-sm font-bold text-[#151B16]">Your Data &amp; Privacy</h2>
          <p className="text-xs text-[#5A655D]">Export all your profile, scans &amp; logs as JSON or delete your account permanently.</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button type="button" onClick={handleExportJson} className="btn-secondary inline-flex items-center gap-1.5 px-3.5 text-xs min-h-[38px]">
            <Download className="h-3.5 w-3.5" aria-hidden="true" />
            Export JSON
          </button>
          <button
            type="button"
            onClick={handleDeleteAccount}
            className="inline-flex items-center gap-1.5 rounded-xl border border-[#FECACA] bg-[#FEF2F2] px-3.5 text-xs font-semibold text-[#B91C1C] hover:bg-[#FEE2E2] min-h-[38px]"
          >
            <ShieldAlert className="h-3.5 w-3.5" aria-hidden="true" />
            Delete Account
          </button>
        </div>
      </section>
    </div>
  );
}
