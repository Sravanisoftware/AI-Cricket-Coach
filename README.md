# AI Cricket Coach

A full-stack, production-structured Generative AI and Retrieval-Augmented Generation (RAG) coaching platform for cricketers and coaches.

## Tech Stack
- **Frontend**: React.js (`.jsx`), Vite, Tailwind CSS, TanStack Query, React Router
- **Backend**: Python FastAPI, Pydantic v2, SQLAlchemy 2.0 (Async), Alembic
- **LLM & RAG**: Google Gemini API (`langchain-google-genai`), LangChain, Sentence Transformers (`BAAI/bge-small-en-v1.5`), ChromaDB
- **Relational Database**: PostgreSQL 16
- **Containerization**: Docker & Docker Compose

---

## Core Features
- **Secure Authentication & RBAC**: Argon2 password hashing, JWT access/refresh tokens, `player`, `coach`, and `admin` roles.
- **Player Profile**: Role, batting/bowling styles, experience level, injury notes, and coaching goals injected into every AI prompt.
- **RAG-Powered AI Coach Chat**: Real-time Server-Sent Events (SSE) streaming responses grounded in curated cricket coaching guides with collapsible source citations and relevance scores.
- **Personalized Training Plans**: Structured weekly drill schedules generated via Gemini structured output, with completion tracking and player feedback.
- **Performance Tracking**: Log net sessions, matches, and fitness workouts with automatic batting strike rate, bowling economy, RPE, and dismissal summaries.
- **Cricket Coaching Quizzes**: Curated starter quizzes plus Gemini + RAG quiz generation with instant scoring and source-backed explanations.
- **Knowledge Base Management**: Automatic startup seeding of 7 curated cricket coaching guides + coach/admin upload (`.md`, `.txt`, `.pdf`) with SHA-256 deduplication and ChromaDB vector indexing.

---

## Prerequisites
- **Option A (Recommended)**: Docker & Docker Compose
- **Option B (Local Dev)**: Python 3.11+, Node.js 20+, PostgreSQL 16

---

## Configuration

1. Copy the root environment template:
   ```bash
   cp .env.example .env
   ```
2. Set required secrets in `.env` (and `backend/.env` if running backend locally outside Docker):
   - `GEMINI_API_KEY`: Your Google Gemini API key from Google AI Studio.
   - `JWT_SECRET_KEY`: Generate a strong secret (`python -c "import secrets; print(secrets.token_hex(32))"`).
   - `DATABASE_URL`: PostgreSQL async connection string.
3. For local frontend execution without Docker, create `frontend/.env`:
   ```env
   VITE_API_BASE_URL=http://localhost:8000/api/v1
   ```

> **Security Note**: Never place `GEMINI_API_KEY`, `JWT_SECRET_KEY`, or `DATABASE_URL` in `frontend/.env` or prefix them with `VITE_`.

---

## Running with Docker Compose (Recommended)

```bash
docker compose up --build
```

Services exposed:
- **Frontend**: `http://localhost:5173`
- **Backend API & Swagger Docs**: `http://localhost:8000/docs`
- **PostgreSQL**: `localhost:5432`
- **ChromaDB**: `localhost:8001`

---

## Running Locally Without Docker

### 1. Start PostgreSQL
Ensure a PostgreSQL 16 database matching `DATABASE_URL` in `backend/.env` is running.

### 2. Backend Setup
```bash
cd backend
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# macOS/Linux:
# source .venv/bin/activate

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

Open `http://localhost:5173`.

---

## Running Tests

### Backend Tests
```bash
cd backend
pytest -v
```

### Frontend Build & Lint
```bash
cd frontend
npm run lint
npm run build
```

---

## Production Deployment Notes
- Set `ENVIRONMENT=production` and restrict `CORS_ORIGINS` to your production frontend origin(s).
- Use `CHROMA_MODE=http` pointing to a dedicated persistent ChromaDB service so multiple FastAPI/Uvicorn workers do not share local SQLite files.
- Terminate TLS (HTTPS) via Nginx, Caddy, or a cloud load balancer in front of `frontend` and `backend`.
- Run `alembic upgrade head` as a pre-deploy migration step before rolling out new backend containers.
