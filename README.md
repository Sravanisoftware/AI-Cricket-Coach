# AI Cricket Coach

A full-stack Generative AI and Retrieval-Augmented Generation (RAG) coaching platform designed for cricketers and coaches. It provides personalized coaching guidance, performance analysis, training plans, quizzes, and cricket knowledge retrieval.

## Live Demo

**Live Application:** [AI Cricket Coach](https://ai-cricket-coach.pages.dev)

| Resource | Link |
|---|---|
| Live Frontend | [AI Cricket Coach](https://ai-cricket-coach.pages.dev) |
| Backend API | [Render API](https://ai-cricket-coach-api.onrender.com) |
| API Documentation | [Swagger UI](https://ai-cricket-coach-api.onrender.com/docs) |
| GitHub Repository | [AI-Cricket-Coach](https://github.com/Sravanisoftware/AI-Cricket-Coach) |

### Deployment Architecture

- **Frontend:** Cloudflare Pages
- **Backend:** Render (FastAPI)
- **Database:** Neon PostgreSQL with pgvector
- **AI & Embeddings:** Google Gemini API
- **Containerization:** Docker

> **Note:** The free Render backend may take approximately 30–50 seconds or more to wake up after inactivity.

---

## Tech Stack

- **Frontend:** React.js (JSX), Vite, Tailwind CSS, TanStack Query, React Router
- **Backend:** Python FastAPI, Pydantic v2, SQLAlchemy 2.0 (Async), Alembic
- **LLM & RAG:** Google Gemini API, LangChain, Gemini Embeddings (`models/gemini-embedding-001`, 768 dimensions)
- **Database & Vector Store:** PostgreSQL 16, pgvector, HNSW cosine index
- **Authentication:** JWT access and refresh tokens, Argon2 password hashing
- **Containerization:** Docker and Docker Compose

---

## Core Features

- **Secure Authentication & RBAC:** Argon2 password hashing, JWT access/refresh tokens, and player, coach, and admin roles.
- **Player Profiles:** Batting and bowling styles, experience level, injury notes, and personalized coaching goals.
- **RAG-Powered AI Coach Chat:** Real-time Server-Sent Events (SSE) streaming responses grounded in curated cricket coaching guides stored in pgvector, with source citations and relevance scores.
- **Personalized Training Plans:** Structured weekly drill schedules generated using Gemini, with completion tracking and player feedback.
- **Performance Tracking:** Log net sessions, matches, and fitness workouts with automatic batting strike rate, bowling economy, RPE, and dismissal summaries.
- **Cricket Coaching Quizzes:** Curated starter quizzes and Gemini + RAG quiz generation with instant scoring and source-backed explanations.
- **Knowledge Base Management:** Automatic startup seeding of 7 curated cricket coaching guides (33 chunks), plus coach/admin uploads in `.md`, `.txt`, and `.pdf` formats with SHA-256 deduplication and pgvector indexing.

---

## Prerequisites

Choose either option:

- **Option A (Recommended):** Docker and Docker Compose
- **Option B (Local Development):** Python 3.11+, Node.js 20+, PostgreSQL 16 with the `pgvector` extension

---

## Configuration

1. Copy the root environment template:

   ```bash
   cp .env.example .env
   ```

2. Configure the required backend environment variables in `backend/.env` (or the root `.env` for Docker Compose):

   - `GEMINI_API_KEY`: Your Google Gemini API key from [Google AI Studio](https://aistudio.google.com/).
   - `JWT_SECRET_KEY`: Generate a strong secret:

     ```bash
     python -c "import secrets; print(secrets.token_hex(32))"
     ```

   - `DATABASE_URL`: PostgreSQL async connection string. For local Docker Compose, this is preconfigured in `docker-compose.yml`.

3. For local frontend execution without Docker, create `frontend/.env`:

   ```env
   VITE_API_BASE_URL=http://localhost:8000/api/v1
   ```

> **Security Note:** Never place `GEMINI_API_KEY`, `JWT_SECRET_KEY`, or `DATABASE_URL` in `frontend/.env` or prefix them with `VITE_`. Never commit real secrets to GitHub.

---

## Running Locally with Docker Compose

Build and start the services:

```bash
docker compose up -d --build
```

Services exposed:

| Service | URL |
|---|---|
| Frontend | http://localhost:5173 |
| Backend API & Swagger Docs | http://localhost:8000/docs |
| PostgreSQL | localhost:5432 |

---

## Running Locally Without Docker

### 1. Start PostgreSQL

Ensure PostgreSQL 16 is running with the `vector` extension enabled and configured to match `DATABASE_URL` in `backend/.env`.

### 2. Backend Setup

```bash
cd backend

python -m venv .venv
```

Activate the virtual environment:

**Windows PowerShell:**

```powershell
.\.venv\Scripts\Activate.ps1
```

Install dependencies and start the backend:

```bash
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 3. Frontend Setup

Open another terminal:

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

## Free Production Deployment Guide (₹0/month)

The project can be deployed using free-tier services without adding a payment card, subject to each provider's free-tier limits and policies.

### 1. Database — Neon PostgreSQL

- Create a free project on [Neon](https://neon.tech/).
- Use PostgreSQL with the `pgvector` extension.
- Copy the PostgreSQL connection string and configure it privately as the backend's `DATABASE_URL`.

### 2. Backend — Render

- Connect the GitHub repository to [Render](https://render.com/).
- Use the included [`render.yaml`](https://github.com/Sravanisoftware/AI-Cricket-Coach/blob/main/render.yaml) Blueprint.
- Select the Free Web Service plan.
- Configure these environment variables in Render:

  - `DATABASE_URL`: Your Neon PostgreSQL connection string.
  - `GEMINI_API_KEY`: Your Google Gemini API key.
  - `JWT_SECRET_KEY`: A newly generated strong secret.
  - `CORS_ORIGINS`: `["https://ai-cricket-coach.pages.dev"]`

### 3. Frontend — Cloudflare Pages

- Connect the GitHub repository to [Cloudflare Pages](https://pages.cloudflare.com/).
- Configure the build settings:

  | Setting | Value |
  |---|---|
  | Root directory | `frontend` |
  | Framework preset | None |
  | Build command | `npm run build` |
  | Build output directory | `dist` |

- Add the frontend environment variable:

  ```env
  VITE_API_BASE_URL=https://ai-cricket-coach-api.onrender.com/api/v1
  ```

- Deploy the project.

### 4. CORS Configuration

After deployment, ensure the Render `CORS_ORIGINS` value matches your Cloudflare Pages production URL exactly.

For this deployment:

```env
CORS_ORIGINS=["https://ai-cricket-coach.pages.dev"]
```

### 5. SPA Routing

Frontend single-page application routing is configured through:

[`frontend/public/_redirects`](https://github.com/Sravanisoftware/AI-Cricket-Coach/blob/main/frontend/public/_redirects)

---

## Project Repository

[GitHub — Sravanisoftware/AI-Cricket-Coach](https://github.com/Sravanisoftware/AI-Cricket-Coach)

**Built with React, FastAPI, PostgreSQL, pgvector, and Google Gemini.**
