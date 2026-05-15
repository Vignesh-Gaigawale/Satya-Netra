# SatyaNetra - The Eye of Truth

AI-powered early warning SaaS for detecting multilingual misinformation, propaganda, harmful memes, and coordinated bot networks.

## Folder Structure

```text
backend/        Flask REST API, auth, services, report exports
frontend/       React + Vite + Tailwind dashboard
ai_models/      Indic text, semantic clustering, meme, and bot analysis
graph_engine/   NetworkX and Neo4j graph building/community detection
data_pipeline/  Ingestion and preprocessing pipeline
tests/          Pytest unit/API/integration tests
sample_data/    Demo multilingual social posts
```

## Quick Start

### Backend

```powershell
cd backend
python -m venv .venv
.\\.venv\\Scripts\\Activate.ps1
pip install -r requirements.txt
cd ..
python -m backend.app
```

The API runs at `http://127.0.0.1:5000`.

For full IndicBERT/IndicSBERT model loading, install the optional AI stack:

```powershell
pip install -r requirements-ai.txt
```

Set `LOAD_AI_MODELS=true` only after the model paths in `.env` point to downloaded or fine-tuned model directories.

### Frontend

```powershell
cd frontend
npm install
npm run dev
```

The dashboard runs at `http://127.0.0.1:5173`.

### Tests

```powershell
pip install -r backend/requirements.txt
pytest
```

## Environment

Copy `.env.example` to `.env` and set credentials as needed.

```text
DATABASE_URL=postgresql+psycopg2://satyanetra:satyanetra@localhost:5432/satyanetra
JWT_SECRET_KEY=change-me
TWITTER_BEARER_TOKEN=
INSTAGRAM_ACCESS_TOKEN=
INSTAGRAM_BUSINESS_ACCOUNT_ID=
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=password
REDIS_URL=redis://localhost:6379/0
```

If external credentials are missing, SatyaNetra uses deterministic demo data so the whole product remains runnable. Paste real credentials into `.env`:

```text
TWITTER_BEARER_TOKEN=...
INSTAGRAM_ACCESS_TOKEN=...
INSTAGRAM_BUSINESS_ACCOUNT_ID=...
```

## Docker

```powershell
docker compose up --build
```

This starts PostgreSQL, Neo4j, Redis, Flask, Celery worker, and React.

Then verify database writes and Neo4j sync:

```powershell
python scripts/smoke_check.py
```

## Production Hardening Included

- JWT authentication and role checks
- Account approval toggle
- Password reset token flow
- In-memory API rate limiting
- Audit logs for auth, ingestion, analysis, graph, and reports
- Socket.IO realtime alert events
- PostgreSQL and Neo4j Docker Compose wiring
- Tesseract OCR language configuration for English, Hindi, Bengali, Tamil, and Marathi

## Examiner Demo Mode

Start backend and frontend, then click `Load Demo Data` in the top bar. This populates posts, multilingual analysis results, alerts, campaigns, charts, and report data.

You can also seed from terminal:

```powershell
cd "C:\Users\sarth\Documents\New project"
python scripts/seed_demo.py
```

Then refresh the dashboard.

## API Overview

- `POST /register`
- `POST /login`
- `POST /fetch/twitter`
- `POST /fetch/instagram`
- `POST /analyze/post`
- `POST /analyze/meme`
- `POST /analyze/network`
- `POST /graph/build`
- `GET /graph/communities`
- `GET /dashboard/overview`
- `GET /alerts`
- `GET /reports?format=csv|pdf`

## Architecture

Input sources flow through ingestion, preprocessing, parallel AI analysis, graph analysis, campaign intelligence, alerts, and exports.

```mermaid
flowchart LR
  A["Twitter / Instagram / News / Blogs / Memes"] --> B["Preprocessing"]
  B --> C["IndicBERT Propaganda"]
  B --> D["IndicSBERT Clustering"]
  B --> E["Meme OCR + Fusion"]
  B --> F["Bot Coordination"]
  C --> G["Intelligence Layer"]
  D --> G
  E --> G
  F --> G
  G --> H["PostgreSQL + Neo4j"]
  H --> I["Dashboard / Alerts / Reports"]
```
