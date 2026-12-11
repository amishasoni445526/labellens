# LabelLens — AI Product Label Analyzer

A full-stack web application that analyzes packaged food labels via **Barcode Scanning (Open Food Facts)**, **Groq Vision OCR (`qwen/qwen3.8-27b`)** with an automatic **in-browser `Tesseract.js` fallback**, **deterministic Nutri-Score 2023 (`A–E` & `0–100`)**, **deterministic allergen detection**, **ingredient/E-number/INS explanations**, **scan history & side-by-side comparison**, and a **Personalized Health & Fitness Report** (`gemini-3.5-flash-lite` + deterministic clinical rules) tailored to each user's body metrics, gym goals, and medical conditions.

---

## Architecture

```mermaid
flowchart LR
    U["Mobile / Desktop Browser (React + Vite + Tailwind)"] -->|"1. Barcode (ZXing)"| API["FastAPI on Vercel Serverless (/api)"]
    U -->|"2. Compressed Photo (<=1600px JPEG)"| API
    U -.->|"Offline / No Groq Key Fallback"| TESS["Browser Tesseract.js + Transformers.js"]

    API -->|"Barcode Lookup"| OFF["Open Food Facts API v2"]
    API -->|"Vision OCR (qwen/qwen3.8-27b) & Ingredient AI (gpt-oss-20b)"| GROQ["GroqCloud API"]
    API -->|"Custom Health Report (gemini-3.5-flash-lite)"| GEM["Google Gemini API"]
    API -->|"Nutri-Score 2023 + Allergens + Safe-Serving Rules"| DET["Deterministic Python Services"]
    API -->|"Image Storage"| BLOB["Vercel Blob Storage"]
    API -->|"Users, Health Profiles, Scans, Knowledge Cache"| DB[("Neon Postgres / Local SQLite")]
```

---

## Key Features

### 1. Dual Extraction Pipeline (Barcode + AI Vision + Browser Fallback)
- **Barcode Scanning (`@zxing/browser` + Open Food Facts v2):** Live camera scanner, barcode image upload, or manual EAN/UPC entry (`GET /api/barcode/{code}`). Flags incomplete community records and offers a one-click **Scan Back Label (OCR) to Fill** fallback.
- **Groq Vision OCR (`POST /api/ocr/extract`):** Uses `qwen/qwen3.8-27b` with strict JSON output to read curved, glossy, or multi-column (`Per 100g | Per Serve`) food labels.
- **Zero-Key Browser Fallback:** If `GROQ_API_KEY` is unset, [ScanPage.jsx](file:///c:/Users/amish/OneDrive/Desktop/Projects/hamster/frontend/src/pages/ScanPage.jsx) falls back to upscaled dual-polarity `Tesseract.js` OCR in a Web Worker.

### 2. Deterministic Nutrition Scoring & Allergen Detection
- **Nutri-Score 2023 (`api/services/scoring.py`):** 100% deterministic Python implementation (no LLM scoring), normalized to **per 100g/100ml** and rescaled to `0–100` (`A`–`E`).
- **Allergen Matcher (`api/services/allergens.py`):** Word-boundary keyword/synonym matching for Milk, Peanuts, Tree Nuts, Soy, Gluten/Wheat, Eggs, Fish, Shellfish, Sesame, Mustard, and Sulphites (E220–E228 / INS codes).

### 3. Ingredient & Additive Knowledge Cache
- Checks Neon Postgres (`ingredient_knowledge`) and a curated seed dictionary (`api/services/knowledge_seed.py`) of common E-numbers, INS codes, sweeteners, preservatives, and oils first.
- Unknown ingredients are explained via Groq (`openai/gpt-oss-20b` via `POST /api/ingredients/explain-groq`) or lazy in-browser `Transformers.js` (`SmolLM2-360M-Instruct`), then persisted to Postgres so repeat scans never re-call AI.

### 4. User Accounts, Health Profiles & Personalized Reports
- **Username or Email Sign-In:** Register with `username`, `email`, `password` (Argon2id hashed), `gender`, `weight_kg`, `height_cm`, `fitness_goal` (`General Wellness`, `Gym / Muscle Gain`, `Fat Loss`, `Athletic / Endurance`), `medical_conditions` (`PCOD / PCOS`, `Diabetes / Prediabetes`, `Hypertension`, `High Cholesterol`, `Thyroid`, `Fatty Liver`, `Kidney Care`, `Celiac / Gluten Intolerance`, `Lactose Intolerance`, `Nut / Peanut Allergy`), and custom notes.
- **Persistent Session & Profile Editor:** `httpOnly` JWT cookie (`7 days`) + `/profile` page (`PATCH /api/auth/profile`) with automatic BMI calculation.
- **Hybrid Custom Health Report (`api/services/health_advisor.py`):** Combines deterministic clinical safety rules (hard `Avoid` stops for Celiac/Lactose/Allergies, safe-serving gram caps, ingredient-level glycemic checks when nutrition tables are missing) with **Google Gemini (`gemini-3.5-flash-lite`)** structured output.

### 5. Scan History & Side-by-Side Comparison
- Per-user scan history (`GET /api/scans`, `DELETE /api/scans/{id}`) and side-by-side product comparison (`GET /api/scans/compare?ids=id1,id2`).

---

## Deterministic Nutrition Scoring Formula (Nutri-Score 2023)

Normalized to **per 100g / 100ml** using `serving_size` when `basis == "per_serving"`:

### Negative Points ($N$, max 57)
| Nutrient (per 100g) | Threshold Rule | Max Points |
| :--- | :--- | :---: |
| **Energy (kJ)** | $\le 335$ kJ = 0, then $+1$ per $335$ kJ | 10 |
| **Sugars (g)** | $\le 3.4$ g = 0, then $+1$ per $3.4$ g | 15 |
| **Saturated Fat (g)** | $\le 1.0$ g = 0, then $+1$ per $1.0$ g | 10 |
| **Salt (g)** *(or $\text{Sodium mg} \times 2.5 / 1000$)* | $\le 0.2$ g = 0, then $+1$ per $0.2$ g | 20 |
| **Trans Fat Extension** | $+2$ penalty if trans fat $> 0.5$ g | 2 |

### Positive Points ($P$, max 12)
| Nutrient (per 100g) | Threshold Rule | Max Points |
| :--- | :--- | :---: |
| **Dietary Fibre (g)** | $\le 3.0$ g = 0, then $+1$ per $1.1$ g | 5 |
| **Protein (g)** | $\le 2.4$ g = 0, then $+1$ per $2.4$ g (**0 if $N \ge 11$**) | 7 |

### Rescaling to `0–100` and Grades `A–E`
$$\text{NS} = N - P \quad (\text{range } -12 \text{ to } +57)$$
$$\text{Score}_{0\text{–}100} = \text{clamp}\!\left(\text{round}\!\left(\frac{57 - \text{NS}}{69} \times 100\right),\, 0,\, 100\right)$$

- **A**: 80–100 | **B**: 65–79 | **C**: 50–64 | **D**: 35–49 | **E**: 0–34

---

## Environment Variables

Copy `.env.example` to `.env` for local development:

| Variable | Description | Required Locally? | Required in Prod? |
| :--- | :--- | :---: | :---: |
| `GROQ_API_KEY` | GroqCloud API key (`qwen/qwen3.8-27b` OCR + `gpt-oss-20b`) | Optional (falls back to Tesseract.js) | Recommended |
| `GEMINI_API_KEY` | Google AI Studio key (`gemini-3.5-flash-lite` health report) | Optional (falls back to clinical rules) | Recommended |
| `DATABASE_URL` | Neon Postgres pooled connection string | Optional (falls back to `local_dev.db`) | Yes |
| `DATABASE_URL_UNPOOLED` | Neon Postgres direct connection string (Alembic) | Optional | Yes |
| `BLOB_READ_WRITE_TOKEN` | Vercel Blob token | Optional (falls back to `local://`) | Yes |
| `JWT_SECRET` | Random secret ($\ge 32$ chars) for `httpOnly` JWT cookies | Yes | Yes |
| `FRONTEND_ORIGIN` | Allowed CORS origin (e.g. `http://localhost:5173`) | Yes | Yes |

---

## Local Development

### 1. Backend
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate  |  macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn api.index:app --reload --port 8000
```

### 2. Frontend
```bash
cd frontend
npm install
npm run dev
```
Open **http://localhost:5173/** in your browser.

---

## Running Tests
- **Backend (`pytest`, 22 tests):**
  ```bash
  pytest -v
  ```
- **Frontend (`vitest`, 7 tests) & Production Build:**
  ```bash
  cd frontend && npm test && npm run build
  ```

---

## Deploying to Vercel
1. Import the GitHub repository in the **Vercel Dashboard** (Vercel reads `vercel.json` automatically: `frontend/dist` static build + `/api/*` routed to `api/index.py`).
2. Attach **Neon Postgres** and **Vercel Blob** under **Storage** (automatically injects `DATABASE_URL`, `DATABASE_URL_UNPOOLED`, and `BLOB_READ_WRITE_TOKEN`).
3. Add `GROQ_API_KEY`, `GEMINI_API_KEY`, `JWT_SECRET`, and `FRONTEND_ORIGIN` in **Settings → Environment Variables**.
4. Run Alembic migrations against Neon:
   ```bash
   vercel env pull .env
   alembic upgrade head
   ```
5. Deploy with `vercel --prod` (or push to `main`).
