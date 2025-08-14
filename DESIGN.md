# Design Notes (<= 1 page)

**Tech choices**
- **FastAPI + Pydantic v2** for a fast, typed REST service.
- **SQLAlchemy 2.0 (async)** with **Alembic** for schema & migrations.
- **PostgreSQL** in production; **SQLite** for local/CI.
- **Sentence-Transformers MiniLM** for light, fast embeddings; **HF sentiment** for robustness.
- **GIN pg_trgm** index on `transcript` to accelerate fuzzy search over messy, short phrases common in calls.

**Index rationale**
- `agent_id` & `start_time` allow hot-path filters for list queries.
- `pg_trgm` GIN (or `tsvector` alternative) makes full-text or similarity queries responsive without a separate search service.

**Error handling & validation**
- Uniform error JSON (`{"error": code}`) with 404/401/422.
- Strict query param validation with bounds on paging and sentiment.

**Caching & recomputation**
- Embeddings and sentiment are stored in the `calls` table to avoid recompute.
- Rebuild jobs (Celery/beat) could refresh nightly when models change.

**Scaling ingestion**
- The async generator writes raw JSON (reproducible parsing), batches INSERTs, and can parallelize fetches from external sources.
- For >100k calls/day, move to message-queue ingestion (Kafka/Redis Streams) and worker pools.

**Scaling query traffic**
- Add read replicas and query the leaderboards from a materialized view refreshed on a schedule.
- Push embeddings to a vector DB (pgvector, Qdrant) for sub-ms ANN search.
- Enable pagination with `keyset` (seek by `start_time`) rather than `OFFSET` under high QPS.

**Security**
- Optional JWT middleware; enforce auth on sensitive endpoints.
- Rate-limits via reverse proxy (NGINX/Traefik).

**Background jobs**
- Celery worker/beat can update daily aggregates; in this sample, a placeholder Make target is provided.

**Trade-offs**
- Storing embeddings inline keeps the design simple; pgvector would be preferable at scale.
- Synthetic data ensures CI and onboarding are easy; in production, plug real ETL adapters.
