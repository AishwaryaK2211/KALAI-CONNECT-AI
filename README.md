# KALAI CONNECT AI (கலை · Kalai)

> **From the Hands of Artisans to the Hearts of the World**  
> **Positioning:** *KALAI CONNECT AI is the production and trust layer for Indian artisan commerce, not another marketplace.*  
> **Context:** GAVS Hackathon · Tech4Bharat · Theme: Arts & Heritage · Problem Statement 7.1

---

## Architecture Overview

- **Frontend:** React 18, TypeScript, Tailwind CSS, Framer Motion, Lucide Icons (`frontend/`)
- **Backend:** FastAPI, SQLAlchemy 2.0, Pydantic v2, Alembic migrations (`backend/`)
- **Database:** PostgreSQL 16 (via `docker-compose.yml`), with local SQLite fallback for offline/local evaluation
- **AI Orchestration:** One Central Orchestrator (`backend/app/agents/orchestrator.py`) coordinating 9 specialised modular agent roles with mandatory **Human Approval Gates ("Artisan in Control")**
- **Speech & PDF/QR:** Browser Web Speech API (`ta-IN` / `en-IN`) + ReportLab QR SVG & Tamil Unicode PDF generation (`Nirmala.ttc` / `NotoSansTamil`)

---

## Quick Start (Local Development)

**Windows, fastest:** double-click `start-backend.cmd`, then `start-frontend.cmd`, and open http://127.0.0.1:5173.
The backend **must** be started from the `backend` folder (the script does this). Starting uvicorn from the
project root fails with "No module named app", and the web app then shows sign-in errors because the API is down.
Leave `VITE_API_BASE_URL` empty in development: the Vite dev server proxies `/api` to `127.0.0.1:8000`.

### 1. Backend (FastAPI)

```powershell
cd backend
copy .env.example .env
# Optional: Add GOOGLE_GEMINI_API_KEY and PostgreSQL DATABASE_URL in .env
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

### 2. Frontend (React + Vite)

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

### 3. Production / Docker Compose (with PostgreSQL 16)

```powershell
copy .env.example .env                  # project root: POSTGRES_PASSWORD + public build values (git-ignored)
copy backend\.env.example backend\.env  # backend secrets (git-ignored) — see the checklist below
docker compose up --build
```

The backend container runs `alembic upgrade head` (additive migrations) before starting. `.dockerignore` files keep
`.env` files, databases and uploads out of the images.

---

## Live Deployment

- **Website:** https://kalai-connect-ai.vercel.app (Vercel; `frontend/vercel.json` proxies `/api` and `/uploads` to the backend and serves the SPA)
- **API:** https://kalai-backend-production.up.railway.app (Railway, Docker from `backend/`, persistent volume at `/data`)
- **Database:** Supabase Postgres (session pooler, SSL required, Row Level Security on every table)

Production settings live only in Railway service variables and Vercel project variables (template:
`backend/.env.example`); never in git. Frontend variables: `VITE_API_BASE_URL`, `VITE_MAPS_PUBLIC_KEY`,
`VITE_SHOW_DEMO_LOGINS=false`. Redeploy the frontend with `npx vercel deploy --prod` from `frontend/`, and the backend
with `railway up --service kalai-backend` from `backend/` (or connect the GitHub repo in Railway for automatic deploys).

## Images and Media in Deployment

`backend/uploads/` (runtime files, user uploads) is **not** in git. The imported media is tracked instead in
`backend/media_seed/` (~92 MB, WebP): all 957 folk-painting reference images and the verified product photos, each with
a JSON manifest. On every backend start, a background task copies anything missing from `media_seed/` into
`uploads/`, creates thumbnails, and inserts missing `folk_art_images` rows. It never overwrites an existing file or
record, and never replaces a product photo an artisan uploaded. A fresh server therefore gets every image without the
ZIPs (first start: ~2 minutes in the background; the API is available immediately). The 28 Craft Library photos are
bundled into the frontend build (`frontend/src/assets/craft-library/`).

Keep `uploads/` on a persistent volume (docker-compose already mounts one) so artisans' own uploads survive redeploys.

## Data Imports (safe to re-run, local)

Run from the `backend` folder after `python -m alembic upgrade head`, only when the source ZIPs change. All scripts
are idempotent and never modify or delete existing records.

```
python -m scripts.import_folk_art_dataset "../archive (1).zip"          # 957 folk-painting references -> folk_art_images
python -m scripts.import_folk_art_dataset "../archive (1).zip" --dry-run # validate only
python -m scripts.attach_catalog_images "../LUCKY BLOGS WEBSITE.zip" "../kalai saree.zip"   # verified product photos
python -m scripts.build_media_seed "../archive (1).zip"                 # refresh backend/media_seed for deployment
```

## QR Codes and the Production URL

Every QR code (product Craft Passports, Trust Passports, heritage publications) encodes `PUBLIC_BASE_URL` from
`backend/.env`. Set it to the public **https://** address of the web app (e.g. `https://your-domain`). On the next backend
start, all existing QR images are re-rendered for that address at their existing file paths; the page paths
(`/passport/<code>`, `/trust/<id>`, `/heritage/<code>`) never change, so printed codes stay valid as long as the domain
is kept. In production (`APP_ENV=production`) the backend refuses to start if `PUBLIC_BASE_URL` is not a public https URL.

To scan from a phone during development: set `PUBLIC_BASE_URL=http://<this-PC-LAN-IP>:5173`, start the frontend with
`KALAI_HOST=0.0.0.0` (`set KALAI_HOST=0.0.0.0 && npm run dev`), restart the backend, and keep the phone on the same Wi-Fi.

## Configuration Guide

All secrets live only in git-ignored files (`backend/.env`, `frontend/.env.local`, project-root `.env`) or your host's
secret settings. Never paste keys into code, issues or chat.

**Gemini (AI text).** Create a key at https://aistudio.google.com/apikey and set `GOOGLE_GEMINI_API_KEY` in
`backend/.env`, then restart the backend. Free-tier keys are rate-limited and return HTTP 429 when exhausted. To raise
the limit, open https://aistudio.google.com, then *Usage & billing* → link a Google Cloud billing account to the key's
project (moves it to a paid tier); current per-model limits are on that page. In Google Cloud Console → *APIs &
Services → Credentials*, restrict the key to the "Generative Language API". Every AI feature has a data-grounded
fallback, so the app keeps working (with simpler answers) when Gemini is unavailable.

**Supabase (optional storage/auth integration).** In https://supabase.com/dashboard open your project → **Project
Settings → Data API** (older dashboards: *Settings → API*). Copy **Project URL** (looks like
`https://<project-ref>.supabase.co`) into `SUPABASE_URL` (backend) and `VITE_SUPABASE_URL` (frontend). The
**publishable** key (`sb_publishable_…`) goes in `SUPABASE_PUBLISHABLE_KEY` / `VITE_SUPABASE_PUBLISHABLE_KEY`. A
*secret/service-role* key must never go in any frontend variable. Until `SUPABASE_URL` is set, local storage is used.

**ElevenLabs (optional server voice).** Off by default (`TTS_ENABLED=false`): read-aloud uses the browser's built-in
speech voices. When your ElevenLabs account works, set `TTS_ENABLED=true` and `TTS_API_KEY`. If it fails, the browser
voice is used automatically.

**Admin password.** Change it before deployment (input is hidden, never printed; stored only as a bcrypt hash):

```
cd backend
python -m scripts.set_admin_password --update-env
```

`--update-env` also stores it as `ADMIN_BOOTSTRAP_PASSWORD` in `backend/.env`, which is what a fresh production
database uses to create the admin. Production refuses to start with the published default.

**Demo data in production.** Either set `SEED_DEMO_DATA=false` (only the admin is created) or keep the demo accounts with a
private `DEMO_ACCOUNT_PASSWORD`, and build the frontend with `VITE_SHOW_DEMO_LOGINS=false` to hide one-click demo sign-in.

## Seeded Demonstration Accounts (Fictional · Labelled `is_demo=True`)

- **Lakshmi (Kanchipuram Weaver):** `lakshmi@demo.kalaiconnect.in` / `KalaiDemo2026!`
- **Meena (Madurai Embroidery):** `meena@demo.kalaiconnect.in` / `KalaiDemo2026!`
- **Revathi (Manamadurai Terracotta):** `revathi@demo.kalaiconnect.in` / `KalaiDemo2026!`
- **Chennai Boutique (Buyer):** `chennaiboutique@demo.kalaiconnect.in` / `KalaiDemo2026!`
- **TN Craft Collective (Cooperative):** `collective@demo.kalaiconnect.in` / `KalaiDemo2026!`
- **Platform Verification Officer (Admin):** `officer@kalaiconnect.in` via `/admin-login`. The password is not published:
  it comes from `ADMIN_BOOTSTRAP_PASSWORD` in your `backend/.env`; set or change it with `python -m scripts.set_admin_password --update-env`.

---

## Testing

```powershell
cd backend
python tests\test_kalai_connect.py
```

```powershell
cd frontend
npm run build
```
