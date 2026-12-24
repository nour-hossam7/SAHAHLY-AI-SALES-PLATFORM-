# Sahahly AI Sales Platform — MVP

A functional, demo-ready MVP of the **Sahahly AI Sales Platform** designed to automate initial teacher engagement, verified RAG product discovery, deterministic lead scoring, and human sales handoff for Sahahly's teacher waitlist.

**Core Journey Demonstrated End-to-End:**
`Lead Intake (Manual / CSV) → Bilingual AI Sales Chat → Verified RAG & Profile Extraction → Deterministic Lead Scoring (0–100) → Human Sales Handoff & Takeover`

---

## Architecture Overview

```text
┌────────────────────────────────────────────────────────────────────────┐
│              Next.js 15 + React + TypeScript + Tailwind CSS            │
│  Overview · Leads · AI Chat (EN/AR) · Handoffs · Knowledge Base · Settings │
│               Same-Origin Proxy: /api/* → FastAPI (:8000)              │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │ REST API (JSON / CSV Upload)
┌───────────────────────────────────▼────────────────────────────────────┐
│                       FastAPI Backend (Python 3.12)                    │
│  ├── Routers: dashboard, leads, chat, handoffs, knowledge              │
│  ├── Channel-Independent Conversation Engine (WEB_CHAT active; VOICE ready) │
│  ├── Bilingual Entity & Intent Extractor (Egyptian Arabic & English)   │
│  ├── Modular RAG Pipeline (Verified sahahly.com KB + chunked retrieval)│
│  ├── Deterministic Scoring Engine (Configurable 0–100 backend rules)   │
│  ├── Human Handoff & Sales Summary Service (Auto-pause AI + Takeover)  │
│  └── LLM Provider Abstraction (Ollama → External API → Verified Fallback) │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │ SQLAlchemy ORM
┌───────────────────────────────────▼────────────────────────────────────┐
│          SQLite (Local MVP Default) · PostgreSQL-ready via DATABASE_URL │
└────────────────────────────────────────────────────────────────────────┘
```

---

## Project Structure

```text
SAHAHLY-AI-SALES-PLATFORM-/
├── .env.example                      # Safe environment configuration template
├── .gitignore                        # Excludes .env, .venv, node_modules, DB & caches
├── sample_data/
│   └── demo_teachers_import.csv      # Synthetic CSV for testing safe lead imports
├── backend/
│   ├── requirements.txt
│   ├── app/
│   │   ├── main.py                   # FastAPI app & startup initialization
│   │   ├── config.py                 # Environment settings
│   │   ├── database.py               # Modular SQLAlchemy engine (SQLite / PostgreSQL)
│   │   ├── models.py                 # Lead, Conversation, Message, KnowledgeDocument, ScoringConfig
│   │   ├── schemas.py                # Pydantic request/response contracts
│   │   ├── routers/                  # Modular API endpoints
│   │   └── services/
│   │       ├── lead_service.py       # Lead CRUD, filters, safe CSV import, consent check
│   │       ├── knowledge_base.py     # Verified sahahly.com KB + chunking + bilingual RAG
│   │       ├── extractor.py          # Egyptian Arabic & English entity/intent extractor
│   │       ├── scoring_engine.py     # Deterministic 0–100 lead scoring & breakdown
│   │       ├── handoff_service.py    # Handoff trigger, AI pause, summary, human takeover
│   │       ├── llm_provider.py       # Ollama / OpenAI-compatible / graceful fallback
│   │       ├── conversation_engine.py# Channel-independent orchestrator
│   │       └── demo_seeder.py        # Synthetic demo dataset
│   └── tests/
│       └── test_mvp.py               # End-to-end automated pytest suite
└── frontend/
    ├── package.json
    ├── next.config.ts
    └── src/
        ├── app/
        │   ├── api/[...path]/route.ts # Same-origin /api/* reverse proxy to FastAPI (:8000)
        │   └── ...                    # layout, globals, icon, page
        ├── lib/                       # Typed API client, TypeScript models, EN/AR i18n
        └── components/                # Sidebar, Overview, Leads, LeadDetail, AI Chat, Handoffs, KB, Settings
```

---

## Prerequisites

- **Python 3.11+** (`python` / `py`)
- **Node.js 20+** and **npm**
- **Git**

---

## Run Locally on Windows (PowerShell)

### 1. Clone the Repository & Create `.env`

```powershell
git clone https://github.com/nour-hossam7/SAHAHLY-AI-SALES-PLATFORM-.git
cd SAHAHLY-AI-SALES-PLATFORM-
Copy-Item .env.example .env
```

### 2. Start the Backend (PowerShell Window 1)

```powershell
cd backend
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

> If PowerShell blocks script execution (`Activate.ps1`), either run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once, or run uvicorn directly without activating:
> ```powershell
> .\.venv\Scripts\python.exe -m pip install -r requirements.txt
> .\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
> ```

- **Local Backend Health Check:** `http://localhost:8000/api/health`
- **Interactive Swagger / OpenAPI Docs:** `http://localhost:8000/docs`

### 3. Start the Frontend (PowerShell Window 2)

```powershell
cd frontend
npm install
npm run dev
```

- **Local Frontend App (open in your browser):** `http://localhost:3000`
- Next.js automatically proxies all `/api/*` requests to `http://127.0.0.1:8000`, so no extra CORS or environment configuration is needed.

### 4. Run Automated Backend Tests (PowerShell)

```powershell
.\backend\.venv\Scripts\pytest.exe -v backend\tests\test_mvp.py
```

---

## Run Locally on macOS / Linux (Bash)

```bash
git clone https://github.com/nour-hossam7/SAHAHLY-AI-SALES-PLATFORM-.git
cd SAHAHLY-AI-SALES-PLATFORM-
cp .env.example .env

# Terminal 1 — Backend
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000

# Terminal 2 — Frontend
cd frontend
npm install
npm run dev

# Automated tests
backend/.venv/bin/pytest -v backend/tests/test_mvp.py
```

---

## LLM Provider & Transparent Fallback Mode

The backend uses a modular LLM abstraction (`backend/app/services/llm_provider.py`):
- **`LLM_PROVIDER=auto` (default):**
  1. Uses **local Ollama** if reachable (`OLLAMA_BASE_URL`, `OLLAMA_MODEL`).
  2. Otherwise uses a configured **external OpenAI-compatible provider** if `EXTERNAL_LLM_API_KEY` is set in `.env`.
  3. Otherwise runs cleanly in **Fallback Mode (RAG Only)** — clearly labeled in the UI sidebar and Settings page — using verified `sahahly.com` RAG retrieval, bilingual entity extraction, deterministic scoring, and pricing guardrails without crashing or pretending an external LLM is connected.
- Never commit `.env` or API keys to Git.

---

## 3-Minute Management Demo Script

1. **Overview Dashboard (`Overview`):**
   - Review the 6 KPI cards, visual 6-stage pipeline (`New → Contacted → Engaged → Qualified → Human Handoff → Demo Scheduled`), and synthetic demo leads.
   - Toggle **EN / عربي** in the sidebar to demonstrate full LTR & Arabic RTL support.
2. **Safe Lead Intake (`Leads`):**
   - Click **Import CSV**, download or upload `sample_data/demo_teachers_import.csv`, and confirm imported leads enter in `New` status with zero automatic outreach.
   - Click any lead row to inspect its deterministic score breakdown, channel consent pills, and editable profile.
3. **Live Teacher AI Chat (`AI Chat`):**
   - Click **Reset & Launch Ahmed Demo** (or launch directly from Overview).
   - Send Step #1 (Egyptian Arabic):
     > `"أنا مدرس IGCSE Physics وعندي حوالي 200 طالب. تصحيح الـ past papers بياخد مني وقت كبير. إزاي Sahahly ممكن تساعدني؟"`
     Observe auto-extracted profile (`IGCSE`, `Physics`, `200 students`), verified KB citations, Arabic reply, and live score jump — without re-asking already given info.
   - Send Step #2:
     > `"أنا مهتم أعرف أكتر عن Managed Service."`
     Observe `Managed Service` explanation grounded in `sahahly.com` and score update.
   - Send Step #3:
     > `"ممكن أعرف الأسعار؟"`
     Observe the **pricing guardrail** (no invented prices), automatic **AI pause**, **Hot** deterministic score, structured **AI Sales Summary**, and automatic **Human Handoff**.
4. **Human Sales Takeover (`Handoffs`):**
   - Open **Handoffs**, select Ahmed, read the structured sales summary, click **Take Over Conversation**, send a live human rep reply, and click **Mark Demo Scheduled**.
5. **Verified Knowledge Base & Settings (`Knowledge Base`, `Settings`):**
   - Test a bilingual RAG query in **Knowledge Base** and inspect configurable deterministic scoring thresholds and live LLM/fallback status in **Settings**.

---

## Completed MVP Features

- Lead Management: manual creation, safe CSV import, search & multi-filter table, editable profile drawer, pipeline tracking, per-channel consent storage.
- Bilingual AI Sales Chat (`WEB_CHAT`): natural Egyptian Arabic & English discovery, automatic profile extraction, context memory without repetitive questioning.
- Verified Sahahly Knowledge Base & modular RAG pipeline grounded strictly in official `sahahly.com` information, plus live RAG query tester.
- Deterministic Backend Lead Scoring Engine (0–100) with configurable weights/thresholds (initial demo thresholds: Hot 70–100, Warm 40–69, Cold 0–39) and transparent factor explanations.
- Commercial & Pricing Guardrails + Human Handoff workflow with AI auto-pause, structured sales summary, human rep takeover, live rep replies, and Demo Scheduled progression.
- Branded Next.js Sales Dashboard inspired by `sahahly.com` with full English (LTR) and Arabic (RTL) support and built-in same-origin `/api/*` proxy.
- Automated backend end-to-end test suite (`pytest`).

## Deferred Features & External Dependencies (Post-MVP)

- **Voice Channel (Telephony / SIP / STT / TTS):** Backend conversation engine and data model include channel identifiers (`WEB_CHAT`, `VOICE`), while real telephony/voice infrastructure is intentionally deferred.
- **WhatsApp Business API & Automated Campaigns:** Deferred until official Meta/WhatsApp approval and verified teacher opt-in consent.
- **External Calendar & Full CRM Sync:** Out of scope for MVP.
- **Role-Based Authentication & Production PostgreSQL Deployment:** Database layer is PostgreSQL-ready via `DATABASE_URL`; auth/SSO can be layered cleanly in Phase 2.
