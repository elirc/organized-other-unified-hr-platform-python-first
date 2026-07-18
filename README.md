# Unified HR Platform (Python-First)

This repository recreates a unified HR platform in a Python-first stack so its backend architecture can be compared over time with a TypeScript-first version.

The product combines:

- Multi-tenant HRIS core
- Performance reviews and goals
- Integration hub administration and job processing

The backend is the primary learning artifact. See [docs/architecture/README.md](docs/architecture/README.md) and [docs/learning/guided-reading-path.md](docs/learning/guided-reading-path.md).

## Run It

### Backend

1. Start Postgres:
   - `docker compose up -d`
2. Install backend dependencies:
   - `cd backend`
   - `python -m pip install -e .[dev]`
3. Run migrations:
   - `python -m alembic upgrade head`
4. Seed demo data:
   - `python scripts/seed_demo.py`
5. Start the API:
   - `python -m uvicorn app.main:app --reload`

### Frontend

1. Install frontend dependencies:
   - `cd frontend`
   - `npm install`
2. Optionally set `NEXT_PUBLIC_API_BASE_URL` if the API is not at `http://localhost:8000`
3. Start the frontend:
   - `npm run dev`

## Verify It

- Backend tests: `cd backend && python -m pytest -q`
- Frontend production build: `cd frontend && npm run build`
