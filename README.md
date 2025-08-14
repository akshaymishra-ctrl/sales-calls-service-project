# Sales Call Analytics Microservice

A FastAPI microservice that ingests sales/support call transcripts, stores them durably, and serves actionable analytics and recommendations.

## Quick Start (Local)

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Set env (or edit .env)
export DATABASE_URL=sqlite+aiosqlite:///./dev.db

# 1) Run migrations
alembic upgrade head

# 2) Ingest synthetic transcripts
python -m app.ingestion --count 250

# 3) Launch API
uvicorn app.main:app --reload
```

Visit http://localhost:8000/docs for interactive API docs.

## With Docker Compose (Postgres)

```bash
docker compose up -d --build
docker compose logs -f api
```

## Endpoints

- `GET /api/v1/calls` — list calls with filters: `limit, offset, agent_id, from_date, to_date, min_sentiment, max_sentiment`
- `GET /api/v1/calls/{call_id}` — full details
- `GET /api/v1/calls/{call_id}/recommendations` — five nearest by cosine similarity + 3 coaching nudges
- `GET /api/v1/analytics/agents` — per-agent leaderboard
- `GET /healthz` — health check
- Optional:
  - JWT-protected: `GET /api/v1/protected` (use `app/auth.py#create_token`)
  - WebSocket: `GET /ws/sentiment/{call_id}`

## Ingestion

The ingestion script generates synthetic conversations using Faker and stores the raw payloads in `data/raw/*.json`. It computes:

- `agent_talk_ratio` — excludes common fillers
- `customer_sentiment` — mapped to `[-1, +1]` via a Hugging Face pipeline
- `embedding` — MiniLM L6 v2 normalized vector

You can swap in a public dataset by writing adapters that emit the normalized fields and calling the same DB insert path.

## Storage, Indexing & Search

- SQLAlchemy models and Alembic migrations are provided.
- Indexes: `agent_id`, `start_time`. On PostgreSQL we enable the `pg_trgm` extension and a `GIN` index over `transcript` for fast `ILIKE`/similarity queries common in short, noisy snippets.
  - Alternative: a `tsvector` GIN index (`to_tsvector('english', transcript)`) is ideal for linguistic search; trade-offs are documented in `DESIGN.md`.

## AI

- Embeddings: `sentence-transformers/all-MiniLM-L6-v2`
- Sentiment: `distilbert-base-uncased-finetuned-sst-2-english`
- Coaching nudges: uses OpenAI if `OPENAI_API_KEY` is set; otherwise, a heuristic fallback ensures the endpoint works in CI.

## Quality

- Tests: `pytest -q --cov=app` (see GitHub Actions workflow)
- Static checks: `black`, `isort`, `ruff`, `mypy`
- Docker: `Dockerfile` and `docker-compose.yml`
- Make targets: `make run`, `make ingest`, `make migrate`

## Example cURL

```bash
curl 'http://localhost:8000/api/v1/calls?limit=5'
curl 'http://localhost:8000/api/v1/calls/C0000001_0001'
curl 'http://localhost:8000/api/v1/calls/C0000001_0001/recommendations'
curl 'http://localhost:8000/api/v1/analytics/agents'
```

## Notes

- For Postgres, the migration enables `pg_trgm`. Ensure your role can `CREATE EXTENSION`.
- If running tests in CI, we default to SQLite; embeddings are stored as `LARGE BINARY` regardless of backend.
- To scale, see `DESIGN.md`.
