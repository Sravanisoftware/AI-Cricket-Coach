# AI Cricket Coach

A full-stack, production-structured Generative AI and Retrieval-Augmented Generation (RAG) coaching platform for cricketers and coaches.

## Live Demo

**Live Application:** [AI Cricket Coach](https://ai-cricket-coach.pages.dev)

| Resource | Link |
|---|---|
| Live Frontend | [ai-cricket-coach.pages.dev](https://ai-cricket-coach.pages.dev) |
| Backend API | [ai-cricket-coach-api.onrender.com](https://ai-cricket-coach-api.onrender.com) |
| API Documentation | [Swagger UI](https://ai-cricket-coach-api.onrender.com/docs) |
| GitHub Repository | [AI-Cricket-Coach](https://github.com/Sravanisoftware/AI-Cricket-Coach) |

### Deployment Architecture

- **Frontend:** Cloudflare Pages
- **Backend:** Render (FastAPI)
- **Database:** Neon PostgreSQL with pgvector
- **AI & Embeddings:** Google Gemini API
- **Containerization:** Docker

*Note: The free Render backend may take approximately 50 seconds or more to wake up after inactivity.*

---

## Tech Stack

- **Frontend:** React.js (.jsx), Vite, Tailwind CSS, TanStack Query, React Router
- **Backend:** Python FastAPI, Pydantic v2, SQLAlchemy 2.0 (Async), Alembic
- **LLM & RAG:** Google Gemini API (gemini-3.5-flash-lite + gemini-3.5-flash fallback), LangChain, Gemini Embeddings (models/gemini-embedding-001, 768 dimensions)
- **Database & Vector Store:** PostgreSQL 16 + pgvector (HNSW cosine index)
- **Local Containerization:** Docker & Docker Compose

---

## Core Features

- **Secure Authentication & RBAC:** Argon2 password hashing, JWT access/refresh tokens, player, coach, and admin roles.
- **Player Profile:** Role, batting/bowling styles, experience level, injury notes, and coaching goals injected into every AI prompt.
- **RAG-Powered AI Coach Chat:** Real-time Server-Sent Events (SSE) streaming responses grounded in curated cricket coaching guides stored in pgvector, with collapsible source citations, relevance scores, exponential-backoff retries, and verified model fallback.
- **Personalized Training Plans:** Structured weekly drill schedules generated via Gemini structured output, with completion tracking and player feedback.
- **Performance Tracking:** Log net sessions, matches, and fitness workouts with automatic batting strike rate, bowling economy, RPE, and dismissal summaries.
- **Cricket Coaching Quizzes:** Curated starter quizzes plus Gemini + RAG quiz generation with instant scoring and source-backed explanations.
- **Knowledge Base Management:** Automatic startup seeding of 7 curated cricket coaching guides (33 chunks) plus coach/admin uploads (.md, .txt, .pdf) with SHA-256 deduplication and pgvector indexing.

---

## Prerequisites
- **Option A (Recommended for Local)**: Docker & Docker Compose
- **Option B (Local Dev)**: Python 3.11+, Node.js 20+, PostgreSQL 16 with `pgvector` extension

---

## Configuration

1. Copy the root environment template:
   ```bash
   cp .env.example .env
   ```
2. Set required secrets in `backend/.env` (or root `.env` for Docker Compose):
   - `GEMINI_API_KEY`: Your Google Gemini API key from Google AI Studio.
   - `JWT_SECRET_KEY`: Generate a strong secret (`python -c "import secrets; print(secrets.token_hex(32))"`).
   - `DATABASE_URL`: PostgreSQL async connection string (for local Docker Compose, this is pre-wired in `docker-compose.yml`).
3. For local frontend execution without Docker, create `frontend/.env`:
   ```env
   VITE_API_BASE_URL=http://localhost:8000/api/v1
   ```

> **Security Note**: Never place `GEMINI_API_KEY`, `JWT_SECRET_KEY`, or `DATABASE_URL` in `frontend/.env` or prefix them with `VITE_`.

---

## Running Locally with Docker Compose

```bash
docker compose up -d --build
```

Services exposed:
- **Frontend**: `http://localhost:5173`
- **Backend API & Swagger Docs**: `http://localhost:8000/docs`
- **PostgreSQL (`pgvector/pgvector:pg16`)**: `localhost:5432`

---

## Running Locally Without Docker

### 1. Start PostgreSQL (`pgvector`)
Ensure a PostgreSQL 16 database with the `vector` extension enabled matches `DATABASE_URL` in `backend/.env`.

### 2. Backend Setup
```bash
cd backend
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1

pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 3. Frontend Setup
```bash
cd frontend
npm install
npm run dev
```

---

## Running Tests

### Backend Lint & Tests
```bash
cd backend
ruff check .
pytest -v
```

### Frontend Lint & Build
```bash
cd frontend
npm run lint
npm run build
```

---

## Free Production Deployment Guide (₹0/month, Zero Payment Card)

The repository is pre-configured for a strict ₹0/month deployment across three zero-card free services:

1. **Database — Neon Free PostgreSQL (`pgvector`)**:
   - Create a free project on [Neon](https://neon.tech). `pgvector` is supported natively on Neon Free Tier.
   - Copy the PostgreSQL connection string (`postgresql://...`). The backend automatically normalizes `postgresql://` and `?sslmode=require` to `postgresql+asyncpg://...?ssl=require` for `asyncpg`.
2. **Backend — Render Free Web Service (Docker)**:
   - Connect your GitHub repository to Render using the included [render.yaml](./render.yaml) blueprint (`rootDir: backend`, `plan: free`, `healthCheckPath: /api/v1/health/live`).
   - Set the secret environment variables in Render (`sync: false` in `render.yaml`):
     - `DATABASE_URL`: Your Neon PostgreSQL connection string
     - `GEMINI_API_KEY`: Your Google Gemini API key
     - `JWT_SECRET_KEY`: A newly generated 64-char hex secret
     - `CORS_ORIGINS`: `["https://<your-pages-project>.pages.dev"]`
   - *Free-tier behavior*: Render Free sleeps after 15 minutes of inactivity (~30–50s wake-up). Because vector chunks persist in Neon `pgvector`, cold starts do **0** embedding API calls after initial seeding.
3. **Frontend — Cloudflare Pages (Free)**:
   - Connect the repository to Cloudflare Pages:
     - **Root directory**: `frontend`
     - **Build command**: `npm run build`
     - **Build output directory**: `dist`
     - **Environment variable**: `VITE_API_BASE_URL=https://<your-render-service>.onrender.com/api/v1`
   - SPA routing is handled automatically by [frontend/public/_redirects](./frontend/public/_redirects).
4. **Update CORS**:
   - Once Cloudflare Pages gives you the live `.pages.dev` URL, ensure `CORS_ORIGINS` on Render matches it exactly (e.g. `["https://ai-cricket-coach.pages.dev"]`).
