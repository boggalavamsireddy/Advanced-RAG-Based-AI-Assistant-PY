# NEXUS AI Architecture

## System Architecture Diagram

```mermaid
flowchart LR
    U[User Browser] --> FE[React + TypeScript + Vite SPA]
    FE -->|REST JSON + Bearer JWT| API[FastAPI API v1]
    API --> AUTH[Auth & Rate Limiter]
    API --> DOC[Document Parser: PyMuPDF / python-docx]
    API --> ATS[ATS & Quality Heuristic Engine]
    API --> MATCH[Explainable Match Engine]
    API --> MENTOR[Career Mentor & STAR Evaluator]
    API --> PDF[PDF Report Generator: ReportLab]
    MENTOR -->|Structured JSON + Pydantic| AI{AI Provider Configured?}
    DOC -->|Structured Extraction| AI
    AI -->|Yes| LLM[OpenAI / Gemini / OpenAI-Compatible]
    AI -->|No or Fallback| DET[Deterministic NLP & Rule Engine]
    API --> DB[(SQLAlchemy: SQLite Dev / PostgreSQL Prod)]
    DOC --> STORE[(Private Per-User Storage)]
    PDF --> STORE
```

## Database Migrations

Migrations are managed by **Alembic** in `backend/alembic/`.

- Generate a new migration after modifying `backend/app/models/models.py`:
  ```bash
  cd backend
  alembic revision --autogenerate -m "describe_change"
  ```
- Apply migrations:
  ```bash
  alembic upgrade head
  ```
- Switch to PostgreSQL in production by setting `DATABASE_URL=postgresql+psycopg://user:pass@host:5432/nexus_ai` in `.env` and installing `psycopg[binary]`.

## Security Controls

- **Password Storage:** `bcrypt` (12 salt rounds).
- **Session Handling:** Signed HS256 JWTs with unique `jti` claims; `POST /api/v1/auth/logout` persists revoked `jti` entries in `revoked_tokens`.
- **File Uploads:** Extension whitelist (`.pdf`, `.docx`), 10 MB cap, magic-byte signature validation (`%PDF-`, ZIP `word/document.xml`), UUID filenames stored outside any static directory, and resolved path-traversal checks.
- **Data Isolation:** Every query scopes strictly by `user_id == current_user.id`.
- **Rate Limiting:** In-memory sliding window protecting authentication and AI mentor endpoints.
