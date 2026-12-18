import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Lock, Mail, User, ArrowRight, ShieldCheck, ScanLine, HeartPulse } from 'lucide-react';
import { useAuth } from '../api/AuthContext';
import { extractApiError } from '../api/client';
import {
  ACTIVITY_LEVELS,
  DIETARY_PREFERENCES,
  FITNESS_GOALS,
  GENDERS,
  REPORT_LANGUAGES,
} from '../constants/healthOptions';
import MedicalConditionPicker from '../components/MedicalConditionPicker';
import { computeLiveBmi } from '../utils/dateAndScore';

export default function AuthPage() {
  const [mode, setMode] = useState('login');
  const [identifier, setIdentifier] = useState('');
  const [email, setEmail] = useState('');
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');

  // Optional personalization fields
  const [gender, setGender] = useState('prefer_not_to_say');
  const [age, setAge] = useState('');
  const [weightKg, setWeightKg] = useState('');
  const [heightCm, setHeightCm] = useState('');
  const [activityLevel, setActivityLevel] = useState('lightly_active');
  const [fitnessGoal, setFitnessGoal] = useState('general_wellness');
  const [medications, setMedications] = useState('');
  const [preferredLanguage, setPreferredLanguage] = useState('en');
  const [conditions, setConditions] = useState([]);
  const [dietPrefs, setDietPrefs] = useState([]);
  const [customNotes, setCustomNotes] = useState('');

  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const { login, register } = useAuth();
  const navigate = useNavigate();

  const liveBmi = computeLiveBmi(weightKg, heightCm);

  function toggleItem(setList, value) {
    setList((prev) => (prev.includes(value) ? prev.filter((x) => x !== value) : [...prev, value]));
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setError('');
    setSubmitting(true);
    try {
      if (mode === 'login') {
        await login(identifier, password);
      } else {
        await register({
          email,
          username: username.trim() || null,
          password,
          gender,
          age: age ? Number(age) : null,
          weight_kg: weightKg ? Number(weightKg) : null,
          height_cm: heightCm ? Number(heightCm) : null,
          activity_level: activityLevel,
          fitness_goal: fitnessGoal,
          medications: medications.trim(),
          preferred_language: preferredLanguage,
          medical_conditions: conditions,
          dietary_preferences: dietPrefs,
          custom_health_notes: customNotes.trim(),
        });
      }
      navigate('/');
    } catch (err) {
      setError(extractApiError(err, 'Authentication failed.'));
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="mx-auto max-w-6xl px-4 py-8 sm:py-10">
      <div className="grid gap-8 lg:grid-cols-[0.85fr_1.15fr] items-start">
        <section className="space-y-5 lg:pt-6">
          <span className="inline-flex items-center gap-1.5 rounded-full bg-[#E8F5EF] border border-[#B7DFCE] px-3 py-1 text-xs font-bold text-[#0F7657]">
            <ShieldCheck className="h-3.5 w-3.5" aria-hidden="true" />
            39 Medical &amp; Allergy Rules + Claim Buster
          </span>
          <h1 className="text-3xl sm:text-4xl font-extrabold tracking-tight text-[#151B16] leading-tight">
            Know what is actually inside your food.
          </h1>
          <p className="text-sm text-[#5A655D] leading-relaxed max-w-[46ch]">
            Scan barcodes, search products, or snap nutrition labels. Get Nutri-Score 2023 grades, allergen traces, personalized safe portions, compensation tips, and shopping swaps tailored to your body and household.
          </p>

          <ul className="space-y-3 text-xs sm:text-sm text-[#313A33]">
            <li className="flex items-start gap-2.5">
              <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-[#E8F5EF] text-[#0F7657]">
                <ScanLine className="h-4 w-4" aria-hidden="true" />
              </span>
              <span>Barcode camera scanner, product name search, and Vision OCR with offline fallback.</span>
            </li>
            <li className="flex items-start gap-2.5">
              <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-[#E8F5EF] text-[#0F7657]">
                <HeartPulse className="h-4 w-4" aria-hidden="true" />
              </span>
              <span>Height, weight &amp; lifestyle fields are completely optional — fill in as much as you like.</span>
            </li>
          </ul>

          <Link to="/" className="btn-secondary inline-flex items-center gap-2 px-5 text-sm">
            Try Guest Quick Scan <ArrowRight className="h-4 w-4" aria-hidden="true" />
          </Link>
        </section>

        <div className="lab-card p-6 sm:p-7 space-y-5">
          <div>
            <h2 className="text-xl font-extrabold text-[#151B16]">
              {mode === 'login' ? 'Sign in to LabelLens' : 'Create your LabelLens profile'}
            </h2>
            <p className="mt-1 text-xs sm:text-sm text-[#5A655D]">
              {mode === 'login'
                ? 'Use your username or email. Your session stays signed in.'
                : 'Optional body metrics & conditions unlock deeper personalized reports.'}
            </p>
          </div>

          <div className="grid grid-cols-2 rounded-xl bg-[#EEF1EB] p-1 border border-[#E2E6DE] text-sm font-semibold">
            <button
              type="button"
              onClick={() => { setMode('login'); setError(''); }}
              className={`rounded-lg py-2 min-h-[40px] transition ${
                mode === 'login' ? 'bg-white text-[#151B16] shadow-xs border border-[#E2E6DE]' : 'text-[#5A655D]'
              }`}
            >
              Sign In
            </button>
            <button
              type="button"
              onClick={() => { setMode('register'); setError(''); }}
              className={`rounded-lg py-2 min-h-[40px] transition ${
                mode === 'register' ? 'bg-white text-[#151B16] shadow-xs border border-[#E2E6DE]' : 'text-[#5A655D]'
              }`}
            >
              Register
            </button>
          </div>

          <form onSubmit={handleSubmit} className="space-y-4">
            {mode === 'login' ? (
              <div>
                <label htmlFor="auth-identifier" className="block text-xs font-bold text-[#151B16] mb-1">
                  Username or Email
                </label>
                <div className="relative">
                  <User className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-[#8A948C]" aria-hidden="true" />
                  <input
                    id="auth-identifier"
                    type="text"
                    required
                    autoComplete="username"
                    value={identifier}
                    onChange={(e) => setIdentifier(e.target.value)}
                    placeholder="username or you@example.com"
                    className="input-lab pl-9"
                  />
                </div>
              </div>
            ) : (
              <div className="grid gap-3 sm:grid-cols-2">
                <div>
                  <label htmlFor="auth-username" className="block text-xs font-bold text-[#151B16] mb-1">
                    Username
                  </label>
                  <div className="relative">
                    <User className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-[#8A948C]" aria-hidden="true" />
                    <input
                      id="auth-username"
                      type="text"
                      required
                      minLength={3}
                      maxLength={30}
                      value={username}
                      onChange={(e) => setUsername(e.target.value)}
                      placeholder="e.g. ananya_fit"
                      className="input-lab pl-9"
                    />
                  </div>
                </div>
                <div>
                  <label htmlFor="auth-email" className="block text-xs font-bold text-[#151B16] mb-1">
                    Email
                  </label>
                  <div className="relative">
                    <Mail className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-[#8A948C]" aria-hidden="true" />
                    <input
                      id="auth-email"
                      type="email"
                      required
                      autoComplete="email"
                      value={email}
                      onChange={(e) => setEmail(e.target.value)}
                      placeholder="you@example.com"
                      className="input-lab pl-9"
                    />
                  </div>
                </div>
              </div>
            )}

            <div>
              <label htmlFor="auth-password" className="block text-xs font-bold text-[#151B16] mb-1">
                Password
              </label>
              <div className="relative">
                <Lock className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-[#8A948C]" aria-hidden="true" />
                <input
                  id="auth-password"
                  type="password"
                  required
                  minLength={8}
                  autoComplete={mode === 'login' ? 'current-password' : 'new-password'}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="At least 8 characters"
                  className="input-lab pl-9"
                />
              </div>
            </div>

            {mode === 'register' && (
              <div className="space-y-4 border-t border-[#E2E6DE] pt-4">
                <div className="flex items-center justify-between">
                  <p className="text-[11px] font-bold uppercase tracking-wider text-[#5A655D]">
                    Personal Health Profile (All Optional)
                  </p>
                  {liveBmi && (
                    <span className="rounded-full bg-[#E8F5EF] border border-[#B7DFCE] px-2.5 py-0.5 font-mono text-[11px] font-bold text-[#0F7657]">
                      BMI {liveBmi}
                    </span>
                  )}
                </div>

                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                  <div>
                    <label htmlFor="reg-gender" className="block text-[11px] font-semibold text-[#5A655D] mb-1">
                      Gender
                    </label>
                    <select id="reg-gender" value={gender} onChange={(e) => setGender(e.target.value)} className="input-lab text-xs">
                      {GENDERS.map((g) => (
                        <option key={g.value} value={g.value}>{g.label}</option>
                      ))}
                    </select>
                  </div>
                  <div>
                    <label htmlFor="reg-age" className="block text-[11px] font-semibold text-[#5A655D] mb-1">
                      Age (opt.)
                    </label>
                    <input id="reg-age" type="number" min="1" max="120" value={age} onChange={(e) => setAge(e.target.value)} placeholder="28" className="input-lab font-mono text-xs" />
                  </div>
                  <div>
                    <label htmlFor="reg-weight" className="block text-[11px] font-semibold text-[#5A655D] mb-1">
                      Weight kg (opt.)
                    </label>
                    <input id="reg-weight" type="number" min="10" max="350" step="0.5" value={weightKg} onChange={(e) => setWeightKg(e.target.value)} placeholder="62" className="input-lab font-mono text-xs" />
                  </div>
                  <div>
                    <label htmlFor="reg-height" className="block text-[11px] font-semibold text-[#5A655D] mb-1">
                      Height cm (opt.)
                    </label>
                    <input id="reg-height" type="number" min="50" max="260" step="0.5" value={heightCm} onChange={(e) => setHeightCm(e.target.value)} placeholder="165" className="input-lab font-mono text-xs" />
                  </div>
                </div>

                <div className="grid sm:grid-cols-3 gap-3">
                  <div>
                    <label htmlFor="reg-goal" className="block text-[11px] font-semibold text-[#5A655D] mb-1">
                      Fitness Goal
                    </label>
                    <select id="reg-goal" value={fitnessGoal} onChange={(e) => setFitnessGoal(e.target.value)} className="input-lab text-xs">
                      {FITNESS_GOALS.map((g) => (
                        <option key={g.value} value={g.value}>{g.label}</option>
                      ))}
                    </select>
                  </div>
                  <div>
                    <label htmlFor="reg-activity" className="block text-[11px] font-semibold text-[#5A655D] mb-1">
                      Activity Level
                    </label>
                    <select id="reg-activity" value={activityLevel} onChange={(e) => setActivityLevel(e.target.value)} className="input-lab text-xs">
                      {ACTIVITY_LEVELS.map((a) => (
                        <option key={a.value} value={a.value}>{a.label}</option>
                      ))}
                    </select>
                  </div>
                  <div>
                    <label htmlFor="reg-lang" className="block text-[11px] font-semibold text-[#5A655D] mb-1">
                      Report Language
                    </label>
                    <select id="reg-lang" value={preferredLanguage} onChange={(e) => setPreferredLanguage(e.target.value)} className="input-lab text-xs">
                      {REPORT_LANGUAGES.map((l) => (
                        <option key={l.value} value={l.value}>{l.label}</option>
                      ))}
                    </select>
                  </div>
                </div>

                <div>
                  <span className="block text-xs font-bold text-[#151B16] mb-1.5">
                    Medical Conditions &amp; Allergies (optional, select any)
                  </span>
                  <MedicalConditionPicker
                    compact
                    selected={conditions}
                    onToggle={(cond) => toggleItem(setConditions, cond)}
                  />
                </div>

                <div>
                  <span className="block text-xs font-semibold text-[#5A655D] mb-1.5">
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
                          className={`rounded-full border px-2.5 py-1 text-[11px] font-semibold transition ${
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

                <div className="grid sm:grid-cols-2 gap-3">
                  <div>
                    <label htmlFor="reg-meds" className="block text-[11px] font-semibold text-[#5A655D] mb-1">
                      Medications (optional)
                    </label>
                    <input
                      id="reg-meds"
                      type="text"
                      value={medications}
                      onChange={(e) => setMedications(e.target.value)}
                      placeholder="e.g. Levothyroxine, Metformin..."
                      className="input-lab text-xs"
                    />
                  </div>
                  <div>
                    <label htmlFor="reg-notes" className="block text-[11px] font-semibold text-[#5A655D] mb-1">
                      Other Notes (optional)
                    </label>
                    <input
                      id="reg-notes"
                      type="text"
                      value={customNotes}
                      onChange={(e) => setCustomNotes(e.target.value)}
                      placeholder="e.g. Low-GI diet, post-workout snacks..."
                      className="input-lab text-xs"
                    />
                  </div>
                </div>
              </div>
            )}

            {error && (
              <div role="alert" className="rounded-xl border border-[#FECACA] bg-[#FEF2F2] px-3 py-2 text-xs text-[#991B1B]">
                {error}
              </div>
            )}

            <button type="submit" disabled={submitting} className="btn-primary w-full text-sm">
              {submitting
                ? 'Please wait...'
                : mode === 'login'
                  ? 'Sign In'
                  : 'Create Account & Save Profile'}
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}
