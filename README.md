# NEXUS AI — The Intelligent Career Operating System

**Your Career. Your Intelligence. Your Next Move.**

NEXUS AI is a full-stack SaaS platform engineered to help professionals analyze resumes, diagnose heuristic ATS readiness, parse and compare job descriptions, evaluate explainable career fit, practice interviews with truth-grounded career mentorship, manage applications, and export PDF dossiers.

---

## Core Modules

1. **Identity & Access (`auth`)** — Registration, login, server-side JWT revocation on logout, bcrypt password hashing, sliding-window rate limiting, and strict per-user resource isolation.
2. **Intelligent Command Center (`dashboard`)** — Real-time metrics computed directly from database records: career readiness score, skill category distribution, application pipeline breakdown, recent matches, and workspace activity log.
3. **Resume Intelligence Engine (`resumes`)** — Secure PDF (`PyMuPDF`) and DOCX (`python-docx`) upload with magic-byte verification, structured extraction (personal info, summary, experience, education, projects, skills, certifications), graceful handling of scanned/image PDFs, and interactive user correction.
4. **Job Intelligence Engine (`jobs`)** — Automated extraction of responsibilities, required skills, preferred skills, qualifications, and experience thresholds, plus side-by-side multi-job comparison.
5. **Career Match Intelligence (`matches`)** — Explainable 6-dimension weighted scoring (Technical Skills 35%, Preferred Skills 10%, Relevant Experience 20%, Project Relevance 15%, Education 10%, Keyword Coverage 10%) with exact matched/missing/partial skills, supporting resume evidence, and explicit scoring limitations.
6. **AI Career Mentor (`mentor`)** — Truth-grounded resume bullet strengthening (never fabricates metrics), phased skill roadmaps, job-specific interview questions, gap-closing project ideas, and interactive STAR interview answer evaluation.
7. **ATS & Resume Quality (`ats_analyzer`)** — Heuristic ATS readiness score, section completeness, readability metrics, weak action verbs, repeated terms, and clarity warnings.
8. **Career Application Control (`applications`)** — Full pipeline lifecycle (`saved` → `applied` → `screening` → `interview` → `offer` / `rejected` / `withdrawn`), interview scheduling, notes, filtering, and response/interview rate analytics.
9. **Report Intelligence (`reports`)** — Multi-section PDF reports generated via `ReportLab` for Resume Analysis, Job Match, Skill Gap, and Career Recommendations, with persistent download history.
10. **Account & Privacy (`account`)** — Profile editing, AI provider/fallback selection, one-click full JSON data export, and permanent cascading account deletion.

---

## Architecture Overview

See [docs/architecture.md](docs/architecture.md) for the full system architecture and Mermaid diagram, and [docs/api.md](docs/api.md) for API endpoint documentation.

```
rag/
├── backend/                  # FastAPI + SQLAlchemy + Alembic + ReportLab + PyMuPDF
│   ├── alembic/              # Database migrations (SQLite dev / PostgreSQL ready)
│   ├── app/
│   │   ├── api/v1/           # Modular REST routers
│   │   ├── core/             # Config, DB session, bcrypt/JWT security, rate limiter
│   │   ├── models/           # Relational SQLAlchemy 2.0 models
│   │   ├── schemas/          # Pydantic v2 request/response contracts
│   │   └── services/         # Parsers, ATS, Match Engine, Mentor, AI Provider, PDF Reports
│   ├── tests/                # Pytest end-to-end journey & security tests
│   └── requirements.txt
├── frontend/                 # React 18 + TypeScript + Vite + Tailwind + TanStack Query + Recharts
│   ├── src/
│   │   ├── components/       # Workspace layout & reusable UI primitives
│   │   ├── context/          # AuthContext
│   │   ├── lib/              # Typed API client
│   │   ├── pages/            # All 10 product modules + Landing/Auth
│   │   └── test/             # Vitest + React Testing Library tests
│   └── package.json
├── docs/                     # Architecture diagram, API docs, screenshots directory
├── .env.example              # Environment configuration template
└── .gitignore
```

---

## Quick Start (Clean Environment)

### 1. Environment Setup

Copy the template and set a strong `SECRET_KEY`:

```bash
cp .env.example .env
```

> **Deterministic Fallback Mode:** If `AI_PROVIDER=none` or `AI_API_KEY` is empty, NEXUS AI automatically runs its documented deterministic NLP/heuristic engine across resume extraction, job parsing, matching, and career mentorship with zero external API keys required.

### 2. Backend Setup & Database Migrations

```bash
cd backend
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate

pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Backend API docs are served at `http://127.0.0.1:8000/docs`.

### 3. Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173` in your browser.

---

## Testing Guide

### Backend Integration & Security Suite (Pytest)

```bash
cd backend
.\.venv\Scripts\pytest.exe -v
```

### Frontend Unit & Component Suite (Vitest + React Testing Library)

```bash
cd frontend
npm test
```

### Production Frontend Build Check

```bash
cd frontend
npm run build
```

---

## Screenshots

See [docs/screenshots/README.md](docs/screenshots/README.md) for verified UI views and screenshot capture instructions.
