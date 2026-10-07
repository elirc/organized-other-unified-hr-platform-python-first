# Unified HR Platform (Python-First)

This repository recreates a unified HR platform in a Python-first stack so its backend architecture can be compared over time with a TypeScript-first version.

The product combines:

- Multi-tenant HRIS core (employees, org units, managers, compensation)
- Performance reviews (review cycles and self-review submission; goals, feedback requests and calibration sessions exist as models only)
- Integration hub administration and job processing (configs, a job queue, retries, logs)

The backend is the primary learning artifact. See [docs/architecture/README.md](docs/architecture/README.md) and [docs/learning/guided-reading-path.md](docs/learning/guided-reading-path.md).

## What is in the repo

| Path | What it is |
|---|---|
| `backend/app/main.py` | FastAPI app factory and the two global error handlers |
| `backend/app/api/routes/` | Thin HTTP routes: `demo.py`, `employees.py`, `review_cycles.py`, `integration_ops.py` |
| `backend/app/core/` | `auth.py` (header → `ActorContext`), `permissions.py`, `enums.py`, `exceptions.py`, `responses.py`, `config.py` |
| `backend/app/services/` | Business rules: employee, review, integration, audit |
| `backend/app/repositories/` | Every SQL query, each one filtered by `tenant_id` |
| `backend/app/jobs/integration_processor.py` | The "worker seam": job processing outside the HTTP layer |
| `backend/app/models/` | SQLAlchemy 2.x models grouped by domain |
| `backend/app/seed.py`, `backend/app/demo_data.py` | Demo dataset and the stable IDs it uses |
| `backend/alembic/versions/c48749a6f9bb_initial_schema.py` | The one migration |
| `backend/tests/` | Seven route-level tests over an in-memory SQLite database |
| `frontend/` | Next.js 15 / React 19 / React Query UI with a demo-session switcher |
| `docker-compose.yml` | PostgreSQL 16 on port 5432, database/user/password all `unified_hr` |

## The HTTP API

All routes are under `/api` (`backend/app/api/router.py:12`). Every route except the demo one requires the two demo headers described below.

| Method | Path | Who may call it (from the services) |
|---|---|---|
| GET | `/api/demo/session-options` | anyone, no headers |
| GET | `/api/employees` | platform admin/support, or tenant admin / HR admin / manager |
| POST | `/api/employees` | tenant admin or HR admin |
| GET | `/api/employees/{id}` | the roles above, or the employee themself |
| PATCH | `/api/employees/{id}` | tenant admin or HR admin |
| GET | `/api/review-cycles` | any platform role, or any tenant role except integration admin |
| POST | `/api/review-cycles/{id}/submit-self-review` | the employee the self-review assignment is about |
| GET | `/api/integration-configs`, `/api/integration-jobs` | platform admin/support, or tenant admin / HR admin / integration admin |
| POST | `/api/integration-jobs`, `/api/integration-jobs/{id}/retry`, `/api/integration-jobs/process` | platform admin, or tenant admin / HR admin / integration admin |

Successful responses are wrapped as `{"data": ...}`; failures raised as `AppError` or caught as request-validation errors are wrapped as `{"error": {"message": ..., "details": ...}}` (`backend/app/core/responses.py`).

## Demo authentication

There is no login. `backend/app/core/auth.py:41-64` reads two headers, `x-demo-user-id` and `x-demo-tenant-id`, looks both up in the database, loads the active membership, and builds an `ActorContext`. Whoever sends a valid pair of IDs *is* that user — treat this as a stand-in for a real identity provider, never as authentication.

The seeded identities (`backend/app/demo_data.py`, `backend/app/seed.py`):

| Session | User ID | Tenant | Role |
|---|---|---|---|
| Platform Admin @ Alpha | `…0201` | Alpha (`…0101`) | platform `PLATFORM_ADMIN`, **no** Alpha membership |
| Alpha HR Admin (Harper) | `…0202` | Alpha | `HR_ADMIN` |
| Alpha Manager (Maya) | `…0203` | Alpha | `MANAGER` |
| Alpha Employee (Eli) | `…0204` | Alpha | `EMPLOYEE`, has the open self-review assignment |
| Alpha Integration Admin (Isa) | `…0205` | Alpha | `INTEGRATION_ADMIN` |
| Beta HR Admin (Bianca) | `…0206` | Beta (`…0102`) | `HR_ADMIN` |

All IDs have the form `00000000-0000-0000-0000-000000000NNN`. Example request (not run here):

```bash
curl -H "x-demo-user-id: 00000000-0000-0000-0000-000000000202" \
     -H "x-demo-tenant-id: 00000000-0000-0000-0000-000000000101" \
     http://localhost:8000/api/employees
```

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

The database URL comes from `APP_DATABASE_URL` and defaults to the Compose database (`backend/app/core/config.py:18-20`). Alembic reads the same setting (`backend/alembic/env.py:13-14`), so the URL in `alembic.ini` is overridden.

Note on steps 3 and 4: `scripts/seed_demo.py` calls `reset_database` (`backend/app/seed.py:69-74`), which runs `Base.metadata.drop_all` and `create_all`. The tables you end up with are therefore created from the models, not by the migration, and every re-seed wipes all data. If the migration and the models ever drift apart, this setup will hide it.

### Frontend

1. Install frontend dependencies:
   - `cd frontend`
   - `npm install`
2. Optionally set `NEXT_PUBLIC_API_BASE_URL` if the API is not at `http://localhost:8000` (`frontend/src/lib/api.ts:13-15`)
3. Start the frontend:
   - `npm run dev`

## Verify It

- Backend tests: `cd backend && python -m pytest -q`
- Frontend production build: `cd frontend && npm run build`

These are the commands the project uses; this README does not record their output. The tests run against SQLite, not PostgreSQL (`backend/tests/conftest.py:20-32`) — see [docs/learning/testing-rationale.md](docs/learning/testing-rationale.md) for what that does and does not prove.

## Known gaps (verified in this snapshot)

- **The browser frontend has no CORS path to the API.** The frontend calls `http://localhost:8000` directly from client components (`frontend/src/lib/api.ts:35-52`, `"use client"` hooks), but `backend/app/main.py` installs no `CORSMiddleware` and `frontend/next.config.mjs` defines no proxy or rewrite. A page on `localhost:3000` calling `localhost:8000` is cross-origin, so the browser should block these calls. `npm run build` cannot catch this. Check it in your browser's dev tools before relying on the UI.
- **Unique-constraint violations become bare 500s.** There is no handler for SQLAlchemy `IntegrityError` in `main.py`, so creating an employee with an email or `external_id` already used in the tenant (unique indexes in `backend/app/models/employee.py:30-33`) fails with an unwrapped 500 instead of a 409 envelope.
- **`EmailStr` needs the `email-validator` package**, which `backend/pyproject.toml` does not declare. If it is not pulled in by another dependency in your environment, importing `app/schemas/employee.py` fails.
- **`python-dateutil` is declared but not imported anywhere.**
- **Several modelled features have no API:** goals, feedback requests, calibration sessions and mapping rules are seeded but no route, service or repository reads them.

## Where to go next

1. [docs/learning/guided-reading-path.md](docs/learning/guided-reading-path.md) — the reading order, with a check for each step.
2. [docs/architecture/request-lifecycle.md](docs/architecture/request-lifecycle.md) — three requests traced line by line.
3. [docs/architecture/auth-and-permissions.md](docs/architecture/auth-and-permissions.md) — the permission matrix and its gaps.
4. [docs/learning/testing-rationale.md](docs/learning/testing-rationale.md) — what the seven tests prove and what they miss.

## About this snapshot

This repository is a single-commit import. The docs under `docs/learning/` describe how the project was built (decisions, PR-like slices, a subagent run, build results); those are the author's record and cannot be re-verified from this snapshot. Everything that points at code was re-checked against this snapshot during a 2026-10 docs pass.
