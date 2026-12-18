# LabelLens — Site Vision, Architecture & Sitemap

## 1. Product Vision
LabelLens helps shoppers and health-conscious users decode packaged food labels in seconds right in the grocery aisle — combining barcode lookup, name search, Vision/Browser OCR, deterministic Nutri-Score 2023 grading, allergen & dietary checks, personalized health verdicts, portion budgeting, healthier swaps, daily intake logging, and side-by-side comparison.

## 2. Target Devices
- Mobile-first (`390px–430px` grocery aisle one-handed use, installable PWA)
- Desktop (`1280px–1440px` comparison, history review, profile setup)

## 3. Stitch Project Metadata
- Status: Pending Stitch MCP connection (`.stitch/DESIGN.md` ready for `stitch:generate_screen_from_text`).
- Production Frontend: `frontend/src/` (React 19 + Vite + Tailwind CSS v4).

## 4. Sitemap
- [x] `/` — Scanner Workspace (Barcode Camera/Manual, Product Name Search, Photo Label OCR with Multi-Photo Nutrition + Ingredients, Guest Quick Scan)
- [x] `/auth` — Sign In & Registration with Health Profile Onboarding
- [x] `/results/:id` — Product Analysis Dashboard (Nutri-Score 2023, NOVA/Eco/Dietary tags, Portion & Daily Budget Slider, Personalized Health Report, Contains vs May Contain Allergens, Hidden Sugar & Ingredient Order Alerts, Edit/Re-Analyze, Healthier Alternatives, Ask AI Q&A, Log to Today, Save/Favorite)
- [x] `/log` — Daily Intake & Macro Budget Tracker (Calories, Protein, Sugars, Sodium vs personal target, meal entries)
- [x] `/history` — Scan History (Search, Grade/Verdict/Allergen Filters, Favorites, CSV Export, Delete, Compare picker)
- [x] `/compare` — Side-by-Side Comparison (2–3 products, green/red nutrient winners, Personalized Verdicts, NOVA, Shared vs Unique Ingredients)
- [x] `/profile` — Health Profile, Dietary Preferences, Custom Avoid List, and Multiple Family Profiles

## 5. Roadmap
- [x] Deterministic scoring fix (incomplete nutrition -> `N/A` instead of fake Grade A) & beverage/oil-cheese category support
- [x] Word-boundary health rules, Contains vs May Contain allergen split, gelatin reclassification
- [x] Rich Open Food Facts extraction (NOVA, Eco-Score, Vegan/Vegetarian/Palm-Oil, Additives) & product name search + barcode caching + healthier alternatives
- [x] Interactive portion calculator, daily intake tracker, family profiles, dietary preferences & custom avoid list
- [x] Edit & re-analyze scans, Ask AI Q&A grounded in product + profile
- [x] Guest Quick Scan mode (no login required to analyze a product)
- [x] PWA manifest + icon + responsive mobile bottom navigation

## 6. Creative Freedom Ideas (Future Iterations)
- Grocery shopping list builder from favorited Safe products
- Barcode shelf-comparison rapid-scan mode (auto-queue 3 snacks in a row)
- Regional nutrition claim verifier ("High Protein", "Sugar Free", "Zero Trans Fat" regulatory checks)
