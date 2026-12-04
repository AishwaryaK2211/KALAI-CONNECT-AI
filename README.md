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
docker compose up --build
```

---

## Seeded Demonstration Accounts (Fictional · Labelled `is_demo=True`)

- **Lakshmi (Kanchipuram Weaver):** `lakshmi@demo.kalaiconnect.in` / `KalaiDemo2026!`
- **Meena (Madurai Embroidery):** `meena@demo.kalaiconnect.in` / `KalaiDemo2026!`
- **Revathi (Manamadurai Terracotta):** `revathi@demo.kalaiconnect.in` / `KalaiDemo2026!`
- **Chennai Boutique (Buyer):** `chennaiboutique@demo.kalaiconnect.in` / `KalaiDemo2026!`
- **TN Craft Collective (Cooperative):** `collective@demo.kalaiconnect.in` / `KalaiDemo2026!`
- **Platform Verification Officer (Admin):** `officer@kalaiconnect.in` / `KalaiAdmin!2026#Secure` (via `/admin-login`)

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
