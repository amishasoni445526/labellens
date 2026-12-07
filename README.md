# LabelLens — AI Product Label Analyzer

A full-stack web application where users upload or capture a photo of a packaged food label and receive a plain-language breakdown within seconds: **deterministic Nutri-Score 2023 (A–E & 0–100)**, **deterministic allergen warnings**, **ingredient/E-number/INS explanations**, **scan history**, and **side-by-side product comparison**—running OCR and local AI **100% inside the user's browser** with zero external LLM API calls.

> **Disclaimer:** Informational only, not medical advice. Always verify physical product packaging directly for allergies or medical dietary needs.

---

## Architecture

```mermaid
flowchart LR
    U[Mobile / Desktop Browser] --> C["Canvas Resize (<=1600px JPEG)"]
    C --> T["Tesseract.js Web Worker (OCR + Confidence)"]
    T --> P["Deterministic Label Parser"]
    P -->|Multipart Image + JSON| API["FastAPI on Vercel Serverless (/api)"]
    API -->|Validate & Store| BLOB["Vercel Blob Storage"]
    API -->|Nutri-Score 2023 & Allergens| SC["Deterministic Python Services"]
    API -->|Users, Scans, Cache| DB[("Neon Postgres via Vercel Marketplace")]
    API -->|Unknown Ingredients| AI["Lazy Transformers.js (SmolLM2-360M) in Browser"]
    AI -->|Cache New Explanations| API
```

### Tech Stack
- **Frontend (`/frontend`)**: React 19 (Vite), React Router, Tailwind CSS v4, Axios, `tesseract.js`, `@huggingface/transformers` (WebGPU/WASM).
- **Backend (`/api`)**: FastAPI (Python 3.12) deployed as Vercel Python serverless functions (`api/index.py`), Pydantic v2, Argon2id + `httpOnly` JWT cookies.
- **Database**: Neon Postgres (`$0/mo` free tier via Vercel Marketplace) with SQLAlchemy 2 (`pool_pre_ping=True`) + Alembic migrations (`/migrations`). Automatically falls back to local SQLite when `DATABASE_URL` is unset for offline dev/testing.
- **Image Storage**: Vercel Blob (`$0/mo` Hobby tier) via the official `vercel` Python SDK.

---

## Deterministic Nutrition Scoring Formula

The backend (`api/services/scoring.py`) implements the **updated 2023 Nutri-Score General Foods algorithm** normalized to **per 100g / 100ml** (using `serving_size` when `basis == "per_serving"`):

### 1. Negative Points ($N$, max 57)
| Nutrient (per 100g) | Threshold Rule | Max Points |
| :--- | :--- | :---: |
| **Energy (kJ)** | $\le 335$ kJ = 0, then $+1$ per $335$ kJ | 10 |
| **Sugars (g)** | $\le 3.4$ g = 0, then $+1$ per $3.4$ g | 15 |
| **Saturated Fat (g)** | $\le 1.0$ g = 0, then $+1$ per $1.0$ g | 10 |
| **Salt (g)** *(or $\text{Sodium mg} \times 2.5 / 1000$)* | $\le 0.2$ g = 0, then $+1$ per $0.2$ g | 20 |
| **Trans Fat Extension** | $+2$ penalty if trans fat $> 0.5$ g | 2 |

### 2. Positive Points ($P$, max 12)
| Nutrient (per 100g) | Threshold Rule | Max Points |
| :--- | :--- | :---: |
| **Dietary Fibre (g)** | $\le 3.0$ g = 0, then $+1$ per $1.1$ g | 5 |
| **Protein (g)** | $\le 2.4$ g = 0, then $+1$ per $2.4$ g (**0 if $N \ge 11$**) | 7 |

### 3. Rescaling to `0–100` and Grades `A–E`
$$\text{NS} = N - P \quad (\text{range } -12 \text{ to } +57)$$
$$\text{Score}_{0\text{–}100} = \text{clamp}\!\left(\text{round}\!\left(\frac{57 - \text{NS}}{69} \times 100\right),\, 0,\, 100\right)$$

- **A**: 80–100 | **B**: 65–79 | **C**: 50–64 | **D**: 35–49 | **E**: 0–34

---

## Environment Variables

Copy `.env.example` to `.env` for local development:

| Variable | Description | Required in Prod? |
| :--- | :--- | :---: |
| `DATABASE_URL` | Neon Postgres pooled connection string | Yes |
| `DATABASE_URL_UNPOOLED` | Neon Postgres direct connection string (used by Alembic) | Yes (for migrations) |
| `BLOB_READ_WRITE_TOKEN` | Vercel Blob read/write token | Yes |
| `JWT_SECRET` | Random secret ($\ge 32$ chars) for signing `httpOnly` JWT cookies | Yes |
| `FRONTEND_ORIGIN` | Allowed CORS origin (e.g. `http://localhost:3000` or your Vercel URL) | Yes |

---

## Local Development

### 1. Backend Setup
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate  |  macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
uvicorn api.index:app --reload --port 8000
```

### 2. Frontend Setup
```bash
cd frontend
npm install
npm run dev
```

### 3. Unified Local Stack via Vercel CLI
```bash
npm i -g vercel
vercel env pull .env
vercel dev
```

---

## Running Tests
- **Backend (`pytest`, 13 tests including Nutri-Score 2023, allergens, auth, Blob validation, caching, and E2E label image flow):**
  ```bash
  pytest -v
  ```
- **Frontend (`vitest`, parser & UI component tests):**
  ```bash
  cd frontend && npm test
  ```
- **Production build check:**
  ```bash
  cd frontend && npm run build
  ```

---

## Deploying to Vercel

### Option A: Vercel CLI
1. Install and link: `vercel login && vercel link`
2. Add **Neon Postgres** and **Vercel Blob** from the Vercel Marketplace/Storage tab in your project dashboard.
3. Set `JWT_SECRET` and `FRONTEND_ORIGIN` via `vercel env add`.
4. Run database migrations against Neon:
   ```bash
   vercel env pull .env
   alembic upgrade head
   ```
5. Deploy: `vercel --prod`

### Option B: Vercel Dashboard (GitHub Import)
1. Push this repository to GitHub and import it in the Vercel Dashboard.
2. Vercel reads `vercel.json` automatically (`frontend/dist` static build + `/api/*` routed to `api/index.py`).
3. Attach **Neon Postgres** + **Vercel Blob** under **Storage**, set `JWT_SECRET`, and trigger a deploy.

---

## Known Limitations
- **OCR Accuracy on Curved/Low-Light Packaging:** Browser `Tesseract.js` performs best on flat, well-lit labels. Low-confidence captures (`<45%` or `<15` chars) prompt a retake or manual edit.
- **Browser Model First-Run Download:** Explaining previously unseen ingredients uses `SmolLM2-360M-Instruct` (~250–350 MB, cached in browser OPFS/IndexedDB after first use) and falls back cleanly if WebGPU/WASM is unavailable.
- **Nutri-Score Fruit/Veg/Nut %:** Packaged labels rarely list exact fruit/vegetable percentage, so the optional $+5$ FVL component is omitted unless extended in future versions.
- **Out of Scope for v1:** Barcode scanning (Open Food Facts), multi-language OCR, personalized health profiles, product alternatives, and offline PWA mode.
