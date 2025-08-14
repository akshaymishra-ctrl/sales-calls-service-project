.PHONY: dev-up dev-down format lint type test run ingest migrate revision
dev-up:
	docker compose up -d --build
dev-down:
	docker compose down -v
format:
	black . && isort .
lint:
	ruff check .
type:
	mypy app
test:
	pytest -q --cov=app --cov-report=term-missing
run:
	uvicorn app.main:app --reload --port 8000
ingest:
	python -m app.ingestion --count 250
migrate:
	alembic upgrade head
revision:
	alembic revision -m "manual change"
