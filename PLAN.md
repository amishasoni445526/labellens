# AI Product Label Analyzer — Implementation Plan

## 1. Architecture Overview
- **Frontend (`/frontend`)**: React (Vite) + React Router + Tailwind CSS + Axios.
  - Runs **100% client-side AI & OCR** (zero external LLM API calls):
    - **Image Preprocessing**: Resizes/compresses uploaded or camera-captured images on an HTML5 `<canvas>` to `<= 1600px` JPEG (`~200–500 KB`, well under Vercel's 4.5 MB limit).
    - **OCR**: `Tesseract.js` (Web Worker) extracts `raw_text` and word-level confidence. Low-confidence or empty text triggers the *"Couldn't read this, retake the photo"* flow.
    - **Structured Parsing**: Deterministic JS parser extracts `{ingredients[], nutrition{}, serving_size}` from `raw_text` (with an editable review step).
    - **Ingredient Explanations**: Checks backend `ingredient_knowledge` cache + curated E-number/additive dictionary first; for unknown ingredients, lazily loads a small `Transformers.js` model (`SmolLM2-360M-Instruct` / `Qwen2.5-0.5B-Instruct`, cached in browser OPFS/IndexedDB) and saves new explanations back to the backend cache.
- **Backend (`/api`)**: FastAPI (Python) deployed as Vercel Python serverless functions.
  - **Auth**: Email + password (`argon2` hashing) with `httpOnly` cookie JWT.
  - **Storage**: Receives compressed JPEG, validates type (`jpeg`/`png`/`webp`) & size, and uploads to **Vercel Blob** via the `vercel` Python SDK.
  - **Database**: **Neon Postgres** (via Vercel Marketplace, `$0/mo` free tier) with SQLAlchemy (`pool_pre_ping=True`) + Alembic migrations (`/migrations`). Supports an isolated SQLite fallback for `pytest` and offline local dev.
  - **Deterministic Services**:
    - `scoring.py`: Strict UK/EU Nutri-Score 2023 negative/positive points table linearly rescaled to `0–100` and `A–E`.
    - `allergens.py`: Deterministic keyword & synonym matcher (milk, nuts, soy, gluten, eggs, fish, shellfish, sesame, mustard, sulphites).
  - **Rate Limiting**: Postgres-backed sliding window per user/IP on `/api/scans` and `/api/auth`.

## 2. Project File Tree
```text
/
├── frontend/                  # Vite + React + Tailwind + Axios
│   ├── src/
│   │   ├── api/               # Axios client (withCredentials: true)
│   │   ├── components/        # Navbar, ScoreBadge, AllergenAlert, IngredientCard, Disclaimer
│   │   ├── pages/             # Login, Register, ScanPage, ResultsPage, HistoryPage, ComparePage
│   │   ├── services/          # imageCompress.js, ocrWorker.js, labelParser.js, localAi.js
│   │   └── App.jsx
│   ├── package.json
│   └── vite.config.js
├── api/                       # FastAPI backend (Vercel Python serverless)
│   ├── index.py               # FastAPI `app` entrypoint
│   ├── config.py              # Settings from env vars
│   ├── database.py            # SQLAlchemy engine (Neon pool_pre_ping + SQLite test fallback)
│   ├── models.py              # ORM models: User, Scan, ScanIngredient, IngredientKnowledge, RateLimit
│   ├── schemas.py             # Pydantic request/response schemas
│   ├── auth.py                # Argon2 hashing + httpOnly JWT cookie helpers
│   ├── routers/               # auth.py, scans.py, ingredients.py, health.py
│   ├── services/
│   │   ├── scoring.py         # Deterministic Nutri-Score 2023 -> 0-100 & A-E
│   │   ├── allergens.py       # Deterministic allergen keyword/synonym matcher
│   │   ├── knowledge_seed.py  # Built-in E-number / INS / common additive dictionary
│   │   └── blob_storage.py    # Vercel Blob upload wrapper
│   └── requirements.txt
├── migrations/                # Alembic migrations
├── tests/                     # pytest unit & integration tests
├── vercel.json                # Multi-service / rewrite config for frontend + /api
├── .env.example
└── README.md
```

## 3. API Endpoints
- `GET /api/health` — Health check (DB connectivity + version).
- `POST /api/auth/register` — Create account, hash password, set `httpOnly` JWT cookie.
- `POST /api/auth/login` — Verify password, set `httpOnly` JWT cookie.
- `POST /api/auth/logout` — Clear JWT cookie.
- `GET /api/auth/me` — Return current authenticated user.
- `POST /api/scans` — Multipart/JSON: validates image, uploads to Vercel Blob, runs deterministic `scoring.py` & `allergens.py`, saves `Scan` + `ScanIngredient` rows, returns score, allergens, and cached/seed ingredient explanations + list of `unknown_ingredients`.
- `GET /api/scans` — List current user's past scans (paginated).
- `GET /api/scans/{scan_id}` — Get full scan details.
- `GET /api/scans/compare?ids=id1,id2` — Side-by-side comparison of two scans owned by the user.
- `POST /api/ingredients/cache` — Save client-generated (`Transformers.js`) plain-language explanations into `ingredient_knowledge` for future reuse.

## 4. Database Schema (Neon Postgres)
- `users`: `id` (UUID PK), `email` (unique), `password_hash`, `created_at`
- `scans`: `id` (UUID PK), `user_id` (FK -> users), `product_name`, `image_url` (Vercel Blob URL), `raw_text`, `ocr_confidence` (float), `serving_size`, `nutrition_json` (JSONB), `score_numeric` (0–100 int), `score_grade` (A–E), `allergens_json` (JSONB), `created_at`
- `scan_ingredients`: `id` (UUID PK), `scan_id` (FK -> scans), `raw_name`, `normalized_name`, `position` (int)
- `ingredient_knowledge`: `normalized_name` (PK), `display_name`, `category` (preservative/colour/sweetener/etc.), `explanation`, `health_concerns`, `source` (`seed` | `client_ai`), `updated_at`
- `rate_limits`: `id` (PK), `key` (user_id or IP + endpoint), `window_start`, `count`

## 5. Deterministic Scoring Formula (Nutri-Score 2023)
- Normalize nutrition values to **per 100g** (using `serving_size` when provided).
- **Negative points (`N`, 0–55)**:
  - Energy (kJ): 0–10 pts
  - Sugars (g): 0–15 pts
  - Saturated fat (g): 0–10 pts (plus +2 penalty if trans fat > 0.5g/100g, capped)
  - Salt/Sodium (g salt): 0–20 pts
- **Positive points (`P`, 0–15)**:
  - Fibre (g): 0–5 pts
  - Protein (g): 0–7 pts (capped if `N >= 11` per Nutri-Score 2023 rules)
- **Final Nutri-Score (`NS = N - P`, range `-12` to `+55`)** linearly rescaled to **`0–100`** (`score = round(clamp((55 - NS) / 67 * 100, 0, 100))`) and mapped to grades:
  - `A`: 80–100 | `B`: 65–79 | `C`: 50–64 | `D`: 35–49 | `E`: 0–34

## 6. Environment Variables (`.env.example`)
- `DATABASE_URL` — Neon Postgres pooled connection string
- `DATABASE_URL_UNPOOLED` — Neon Postgres direct connection string (for Alembic)
- `BLOB_READ_WRITE_TOKEN` — Vercel Blob token
- `JWT_SECRET` — Secret key for signing `httpOnly` JWT cookies
- `FRONTEND_ORIGIN` — Allowed CORS origin (e.g. `http://localhost:3000` for `vercel dev`)
