export const GENDERS = [
  { value: 'female', label: 'Female' },
  { value: 'male', label: 'Male' },
  { value: 'non_binary', label: 'Non-binary' },
  { value: 'prefer_not_to_say', label: 'Prefer not to say' },
];

export const ACTIVITY_LEVELS = [
  { value: 'sedentary', label: 'Sedentary (Desk job)' },
  { value: 'lightly_active', label: 'Lightly Active (1–3 days/wk)' },
  { value: 'moderately_active', label: 'Moderately Active (3–5 days/wk)' },
  { value: 'very_active', label: 'Very Active (6–7 days/wk)' },
  { value: 'athlete', label: 'Athlete / Heavy Training' },
];

export const STRESS_LEVELS = [
  { value: 'low', label: 'Low' },
  { value: 'moderate', label: 'Moderate' },
  { value: 'high', label: 'High' },
];

export const REPORT_LANGUAGES = [
  { value: 'en', label: 'English' },
  { value: 'hinglish', label: 'Hinglish' },
  { value: 'hi', label: 'Hindi (हिंदी)' },
];

export const FITNESS_GOALS = [
  { value: 'general_wellness', label: 'General Wellness' },
  { value: 'muscle_gain_gym', label: 'Gym / Muscle Gain' },
  { value: 'fat_loss', label: 'Fat Loss / Weight Management' },
  { value: 'endurance', label: 'Athletic / Endurance' },
];

export const MEDICAL_CONDITION_GROUPS = [
  {
    category: 'Metabolic & Hormonal',
    items: [
      'PCOD / PCOS',
      'Diabetes / Prediabetes',
      'Insulin Resistance',
      'Hypothyroidism',
      'Hyperthyroidism',
      'Metabolic Syndrome',
      'Obesity / Weight Management',
    ],
  },
  {
    category: 'Heart & Blood',
    items: [
      'Hypertension (High BP)',
      'Low Blood Pressure',
      'High Cholesterol',
      'High Triglycerides',
      'Heart Disease / Coronary Care',
      'Anemia (Low Iron)',
    ],
  },
  {
    category: 'Digestive & Gut',
    items: [
      'Acid Reflux / GERD',
      'IBS / Sensitive Gut',
      'Celiac / Gluten Intolerance',
      'Lactose Intolerance',
      'Gastritis / Ulcers',
      'Constipation',
    ],
  },
  {
    category: 'Liver, Kidney & Joint',
    items: [
      'Fatty Liver',
      'Kidney Care / CKD',
      'Kidney Stones',
      'Gout / High Uric Acid',
      'Gallbladder Issues',
    ],
  },
  {
    category: 'Allergies & Sensitivities',
    items: [
      'Nut / Peanut Allergy',
      'Dairy / Milk Protein Allergy',
      'Soy Allergy',
      'Egg Allergy',
      'Shellfish / Fish Allergy',
      'Sesame Allergy',
      'Sulphite Sensitivity',
      'Histamine Intolerance',
      'MSG Sensitivity',
    ],
  },
  {
    category: 'Life Stage & Special Care',
    items: [
      'Pregnancy',
      'Breastfeeding',
      'Child / Toddler (2–12y)',
      'Senior Care (60+)',
      'Migraine / Headache Trigger',
      'Acne / Skin Sensitivity',
    ],
  },
];

export const MEDICAL_CONDITIONS = MEDICAL_CONDITION_GROUPS.flatMap((g) => g.items);

export const FAMILY_PRESETS = [
  {
    label: 'Child (2–12y)',
    relationship_label: 'Child',
    medical_conditions: ['Child / Toddler (2–12y)'],
    dietary_preferences: ['no_artificial_colours'],
  },
  {
    label: 'Pregnancy',
    relationship_label: 'Partner',
    medical_conditions: ['Pregnancy'],
    dietary_preferences: [],
  },
  {
    label: 'Senior (BP & Sugar)',
    relationship_label: 'Parent',
    medical_conditions: ['Senior Care (60+)', 'Hypertension (High BP)', 'Diabetes / Prediabetes'],
    dietary_preferences: [],
  },
];

export const DIETARY_PREFERENCES = [
  { value: 'vegetarian', label: 'Vegetarian' },
  { value: 'vegan', label: 'Vegan' },
  { value: 'eggless', label: 'Eggless' },
  { value: 'jain', label: 'Jain' },
  { value: 'halal', label: 'Halal' },
  { value: 'keto', label: 'Keto / Low-Carb' },
  { value: 'palm_oil_free', label: 'Palm-Oil Free' },
  { value: 'no_artificial_colours', label: 'No Artificial Colours' },
];

export const PRODUCT_CATEGORIES = [
  { value: 'general', label: 'General Food' },
  { value: 'beverage', label: 'Beverage / Drink' },
  { value: 'oil_or_cheese', label: 'Oil / Butter / Cheese' },
];

export const QUICK_TAGS = [
  'Breakfast',
  'Snacks',
  'Post-Workout',
  'Beverage',
  'Pantry',
  'Kids',
];
