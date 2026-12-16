# KALAI CONNECT AI — MASTER UPGRADE PROMPT (for Claude Code, run inside the project root)

Act as a Senior Full-Stack Developer, AI Engineer, Database Architect and UI/UX Designer.
Upgrade my **existing** KALAI CONNECT AI application. Add the features below and repair what is broken.

## 0. KNOWN PROJECT FACTS (verify, don't assume)

- Backend: FastAPI + SQLAlchemy 2 + Alembic, `backend/app/` (agents in `app/agents/`, orchestrator `app/agents/orchestrator.py`, specialised agents `app/agents/specialised/`, routers `app/routers/`, services `app/services/`, config `app/core/config.py`).
- DB: SQLite dev fallback (`backend/kalai_connect.db`), PostgreSQL in production. Every schema change goes through a new Alembic migration. Never drop or reset existing data.
- AI: `google-genai` SDK via `app/services/gemini_service.py`. The env var is **`GOOGLE_GEMINI_API_KEY`** (not `GEMINI_API_KEY`). Keep that name. If you add an alias, read both.
- Speech: `STT_PROVIDER` / `TTS_PROVIDER` currently default to `browser_web_speech`. `app/services/speech_service.py` exists. Extend it, don't replace it.
- Frontend: React 18 + Vite + TypeScript + Tailwind, `frontend/src/`. The only env var in use is `VITE_API_BASE_URL`. There is no map library yet. 12-language i18n is in `src/i18n/translations.ts`.
- Branch: `feat-agentic-ai` has many uncommitted changes. **Before any modification, commit the current state or create a new branch `feat-master-upgrade` from it.** Never discard uncommitted work.

## 1. CREDENTIALS: ALREADY CONFIGURED, NEVER PRINT THEM

The real keys are already in **`backend/.env`** and **`frontend/.env.local`**. Both are gitignored. Read them only through settings and `import.meta.env`. Never echo, log, hardcode, or commit them, and never send them to the frontend unless they are public.

| Purpose | Variable | Where | Notes |
|---|---|---|---|
| Gemini | `GOOGLE_GEMINI_API_KEY`, `GEMINI_MODEL` | backend | Already wired. Key starts `AQ.`, so confirm it authenticates. If it fails, report it clearly. |
| Groq STT | `GROQ_API_KEY`, `GROQ_STT_MODEL=whisper-large-v3-turbo`, `GROQ_STT_ENDPOINT=https://api.groq.com/openai/v1/audio/transcriptions` | backend only | language `ta` = Tamil, `en` = English. Multipart upload from the backend. Add `STT_PROVIDER=groq`. Keep browser speech as a fallback. |
| Text-to-Speech | `TTS_API_KEY` | backend only | The key format (`sk_` + 48 hex) looks like **ElevenLabs**. Confirm with one minimal test call before building on it. Add `TTS_PROVIDER=elevenlabs` and fall back to browser speech synthesis. Never clone a voice without consent. |
| Maps | `MAPS_PUBLIC_KEY` (backend) / `VITE_MAPS_PUBLIC_KEY` (frontend) | public | The format (`pk.` + 32 hex) looks like **LocationIQ, not Mapbox**. Verify it. If it is LocationIQ, use Leaflet or MapLibre GL with LocationIQ tiles and its geocoding. Do not add Mapbox. |
| Supabase | `SUPABASE_URL` (**currently EMPTY**), `SUPABASE_PUBLISHABLE_KEY` / `VITE_SUPABASE_*` | public | Supabase is optional. The app does not use it today. Use it only for file storage if `SUPABASE_URL` is supplied. Otherwise use the existing local `uploads/` storage. Never use or request the service-role key in the frontend. |

Update `backend/.env.example` and create `frontend/.env.example` with **placeholders only**. Also add `frontend/.env` to `.gitignore`.
If something needs another credential (for example `SUPABASE_URL` or a server-side Supabase secret), say exactly which variable and which file. Then degrade gracefully.

## 2. INSPECT AND PRESERVE (Phase 1, report before coding)

- Map the frontend, backend, DB models, auth, routers and agents. List features that work and features that are broken.
- Diagnose **each** AI agent: config, API connection, tools, schemas, auth, DB access and response parsing. For each broken agent, give a concrete root cause.
- Inspect the pricing engine and find the **exact code** that inflates prices (multipliers, compounding margins, unit errors, LLM-generated numbers and so on).
- Do NOT rebuild from scratch. Do NOT delete working features. Reuse the existing components, branding, navigation and design system. Prefer additive changes and migrations.

## 3. THREE PRIMARY ROLES ONLY

Artisan, Buyer and Admin. Enforce them on the backend with the existing auth (JWT). External verification officers get restricted reviewer permissions granted by Admin. They are not a 4th role.

- **Artisan:** profile, products, passport, stories, orders, pricing, AI help, collaborations.
- **Buyer:** discover artisans and products, verify passports, order, AI help, track purchases.
- **Admin:** verify artisans, review documents, handle disputes, monitor orders, oversee the platform.

## 4. KALAI TRUST PASSPORT

- Artisans upload their existing government artisan ID (for example the PAHCHAN card). Admins and reviewers review it **manually**.
- Statuses: pending / approved / rejected / additional_info_required, with full verification history.
- On approval, generate a unique KALAI Artisan ID and a Trust Passport with a QR code. The QR opens the public passport page, which shows identity, craft, experience, verification status, achievements, products and story.
- State clearly that the passport is **platform-issued, not government-issued**. Do not invent government or Aadhaar integrations. Store ID documents privately, mask ID numbers, and never show them publicly.
- Give each product its own QR code linking to the product, the artisan's passport and the craft story.

## 5. DIGITAL CRAFT STORYTELLING

The flow is: voice recording in a regional language → Groq STT → Gemini story draft → arrange images and videos → **artisan approval (mandatory)** → publish.
Artisans can upload workshop photos, process videos, materials, tools and finished products.
Each story page has: artisan intro, craft history, making process, media gallery, cultural heritage, voice narration, related products, a passport link and a purchase action.
AI may write captions, translations, layouts and narration. It must never fabricate evidence, achievements or personal history.

## 6. TWO CONVERSATIONAL ASSISTANTS

Build separate chat-style assistants that store conversation history.

- **Artisan Assistant:** pricing and profit, production time and capacity, materials, sales improvement, order management, cancelled-order recovery, collaboration ideas, passport status.
- **Buyer Assistant:** product discovery, artisan verification, purchase guidance, bulk orders, customisation, order tracking, passport explanations.

Both accept text and voice in Tamil, English and the other supported languages. Answer from real database data through tool calls that check permissions. Never invent prices, stock, orders or buyer interest.

## 7. PROFILE VOICE INTRODUCTION

Add a speaker icon to artisan and buyer profiles. It narrates **approved** profile data: specialisation, experience, achievements and verification status. Use either a consented voice recording or TTS. Never fabricate content or clone a voice without permission.

## 8. INTERACTIVE MAPS (2D first)

- **Buyer map:** nearby opted-in artisans. Filter by craft, category, product, distance and verification status. Panels for profile, products, story and enquiry.
- **Artisan map:** nearby opted-in business buyers, matched to surplus or cancelled stock and permitted requirements. Enquiries go out only after the artisan approves them.
- Include search, markers, clustering, zoom and info panels. The layout must be responsive and premium.
- Location visibility is opt-in. Show approximate or area-level locations by default. Never show an exact home address without consent.

## 9. BULK ORDER COLLABORATION

1. A buyer creates a bulk order.
2. Artisans are matched on craft, capacity, quantity and deadline.
3. Invitations go out to several artisans, who can accept, reject or negotiate.
4. Accepting artisans join a shared workspace.
5. Quantities, deadlines and responsibilities are agreed by everyone involved.
6. Progress is tracked.
7. **Deterministic** backend earnings split. Each artisan approves their commitment and compensation.

## 10. DIGITAL ORDER ACKNOWLEDGEMENT (PDF)

When an artisan accepts an order, generate a PDF with: order reference, both parties, product, quantity, agreed price and total, delivery timeline, terms, acceptance timestamp, and a verification URL and QR.
Store it privately, keep versions, and write an audit trail.
Call it a "Digital Order Acknowledgement". Do not call it a legal digital signature.

## 11. AI WHAT-IF SIMULATOR

Artisans can ask questions like: Can I finish in 15 days? Will I profit? What if material costs rise? What if I negotiate? What if I collaborate? Can I handle several orders at once?
Show revenue, material cost, labour cost, total cost, profit, margin, workload, materials needed, capacity, completion time and deadline risk.
Compare scenarios: accept / negotiate / change quantity / collaborate / reject. **The backend does the maths deterministically. Gemini only explains the results.**

## 12. AI CANCELLED ORDER RESCUE

When a buyer cancels after production has started:

- Load the real order.
- The artisan confirms how many units are complete or partial and which materials are unused.
- Calculate the financial exposure.
- Find compatible **active** buyer requirements and nearby opted-in buyers.
- Suggest relisting, customisation or material reuse, and explain why each suggestion fits.

Never fabricate buyers. Never contact anyone without the artisan's approval.

## 13. FIX THE PRICING ENGINE (CRITICAL)

Inputs: material quantity and unit cost, wastage %, labour hours and rate, packaging, energy, transport, overhead, dimensions, quality, complexity and customisation.

```
Material Cost   = Σ(quantity × unit cost) × (1 + wastage%)
Labour Cost     = labour hours × labour rate
Production Cost = Material + Labour + Other Expenses + Overhead
Profit          = Selling Price − Production Cost
Margin %        = Profit / Selling Price × 100
```

Display: the full cost breakdown, the minimum sustainable price, the comparable market range (only from recorded observations, verified quotations or authorised APIs, matched on category, material, size, quality, technique and date, with source and date shown), a suggested range, profit and margin, an explanation, and the last-updated date.
If there is no market data, say "No comparable market data", not a made-up number. Never use arbitrary multipliers or invent live prices, and never push a price below sustainable cost. The artisan has the final say on price. Buyers never see the cost breakdown.
Add unit tests that would have caught the old inflation bug.

## 14. REPAIR AND INTEGRATE ALL AI AGENTS

Keep working agents and avoid duplicates. Route everything through the central orchestrator. The agents are: Voice-to-Business, Product Listing, Trust Passport, Pricing, Buyer Matching, Collaboration, Negotiation, Demand Analysis, Storytelling, Artisan Growth, What-If Simulator, Cancelled Order Rescue, Artisan Chatbot and Buyer Chatbot.
Finance, permissions, capacity checks, order acceptance and allocation stay as deterministic backend code. They are never uncontrolled LLM decisions.
Log every run (the `agent_execution_logs` migration already exists).
If Gemini is unavailable, return a clear error or the existing rule-based fallback. Never return fake results.

## 15. DATABASE AND RECORDS

Persist all of the following with UUIDs, timestamps, actor IDs, access control and version history:

- Users and profiles; credential submissions; verification history; passports
- Products and QR codes; stories and media; conversations
- Orders and negotiations; collaboration invites and commitments
- Pricing calculations; simulations; rescue cases; acknowledgements
- Notifications; audit logs; agent runs

## 16. UI/UX

Keep the KALAI branding (Heritage Ivory palette, logo, navigation). Build new features into the existing role dashboards. The UI must be responsive and accessible (WCAG AA), with real loading, empty and error states. **Every button must do something real. No static mock data.**

## 17. TESTING (only report what you actually ran)

Cover:

- Registration and login, including invalid credentials
- Role permission denials
- Dashboards, products, orders, every agent
- STT with a real Tamil and an English sample; TTS
- Maps; passport and QR flow; story approval flow; both assistants
- Collaboration split; PDF; pricing (unit tests); simulator; rescue
- Missing data, network failure and insufficient capacity cases

Run the existing `backend/tests` and `npm run build` for the frontend. Show the actual results.

## 18. PHASES AND FINAL REPORT

Work in phases and commit after each one with a clear message:

1. Inspect
2. Report the architecture and problems (**stop and show me this report before Phase 3**)
3. Repair agents
4. Secure the config
5. Fix pricing
6. Passport and QR
7. Storytelling and voice
8. Assistants
9. Maps
10. Collaboration and PDF
11. Simulator
12. Rescue
13. Regression and security tests

Final report: the architecture you found, features preserved, agents repaired (with root causes), features built, APIs connected and verified, credentials still needed, DB migrations, files changed, tests actually run with results, pending work and limits, and the run commands.

### NON-NEGOTIABLE

Do not rebuild the project. Do not remove working features. Do not destroy data. Do not invent government verification, market rates, buyers, achievements or integrations. Do not expose keys or personal data. Build working, backend-integrated features, not just screens.

**KALAI: Trust the Artisan. Understand the Craft. Make Better Decisions. Connect Without Boundaries.**
*From the Hands of Artisans to the Hearts of the World.*
