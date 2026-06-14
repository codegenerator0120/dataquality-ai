# DataQuality

Validate PostgreSQL tables with suggested rules and pandas-based checks.

## Features

| Feature | Description |
|---|---|
| **Table Explorer** | Connect to Postgres, browse tables, inspect schema and samples |
| **Rule suggestions** | OpenAI suggests rules from schema, stats, and sample rows |
| **Typed rules** | Write rules in English; parsed to Great Expectations-style checks |
| **Rule management** | Accept, reject, or delete rules |
| **Validation** | Run accepted rules against live data |
| **Results** | Pass/fail counts, failure details, run history |

## Stack

**Backend:** FastAPI · SQLAlchemy 2 (async) · Alembic · OpenAI · Pydantic v2 · pandas

**Frontend:** Next.js 14 · TypeScript · TailwindCSS · TanStack Query · Zustand

**Infrastructure:** PostgreSQL · Docker · docker-compose

## Setup

### Prerequisites

- Docker & docker-compose
- OpenAI API key

### Quick Start

```bash
cd Outmarket
echo "OPENAI_API_KEY=sk-your-key" >> backend/.env
docker compose up --build
open http://localhost:3000
```

### Demo Database

Docker Postgres seeds these tables on first startup:

- `demo_customers`
- `demo_orders`
- `demo_employees`
- `demo_events`

They include intentional bad data (duplicate emails, invalid formats, negative amounts, etc.) for testing validations.

Connection string when using Docker Compose in the app:

```text
postgresql://postgres:postgres@postgres:5432/dataquality
```

From your host machine (psql, etc.):

```text
postgresql://postgres:postgres@localhost:5432/dataquality
```

To reseed, wipe the volume:

```bash
docker compose down -v
docker compose up --build
```

### Local Development (without Docker)

**Backend:**
```bash
cd backend
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
alembic upgrade head
uvicorn app.main:app --reload
```

**Frontend:**
```bash
cd frontend
npm install
cp .env.local.example .env.local
npm run dev
```

## Architecture

```
Outmarket/
├── backend/
│   ├── app/
│   │   ├── api/routes/
│   │   ├── services/
│   │   ├── repositories/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── ai/
│   │   └── core/
│   └── alembic/
└── frontend/
    └── src/
        ├── app/
        ├── components/
        ├── services/
        ├── store/
        └── types/
```

**Backend:** async SQLAlchemy + asyncpg. Rule evaluation uses pandas (GE naming, not a full GE project).

**Validation:** runs synchronously; fetches table data into a DataFrame per run.

**AI:** JSON-only prompts in `backend/app/ai/prompts.py`. Invalid columns are dropped; deterministic fallback if the API fails.

**Layers:** routes → services → repositories.

## API Reference

```
POST   /api/data-sources              Create a data source
GET    /api/data-sources              List data sources
POST   /api/data-sources/{id}/test    Test connection

GET    /api/tables/{source_id}                     List tables
GET    /api/tables/{source_id}/{table_name}        Profile table

POST   /api/rules/generate                         Suggest rules
POST   /api/rules/from-natural-language            Parse English rule
GET    /api/rules/{source_id}/{table_name}         List rules
PATCH  /api/rules/{rule_id}/accept                 Accept rule
PATCH  /api/rules/{rule_id}/reject                 Reject rule
DELETE /api/rules/{rule_id}                        Delete rule

POST   /api/validations/run                        Run validation
GET    /api/validations/run/{run_id}               Get run + results
GET    /api/validations/runs/{source_id}           List run history
```

## Prompts

Templates live in `backend/app/ai/prompts.py`:

- JSON output only
- Column names validated against the table schema before save
- Only expectation types that `rule_evaluator.py` supports
- Deterministic fallback when OpenAI fails

## Limits

| Decision | Why |
|---|---|
| Pandas in-memory | Fine for demo-sized tables; large tables need sampling |
| Same Postgres for app + user data | Simple setup for MVP |
| No Celery/Redis | Validation is sync; no job queue yet |
| JSON mode for OpenAI | Structured output; slightly slower than streaming |

## TODO

- Scheduled validation runs
- Alerting on failures
- Multi-schema support
- Rule versioning
