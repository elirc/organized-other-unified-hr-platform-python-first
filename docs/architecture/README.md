# Architecture Overview

This repo is a Python-first recreation of a unified HR platform with three product areas living inside one multi-tenant backend: HRIS core, performance workflows, and integration operations. The main learning goal is to show how a backend-oriented product team can keep validation, permissions, tenant scoping, business rules, and job processing explicit instead of letting them spread across route handlers or UI code.

The app is a modular monolith. `backend/app/main.py` creates one FastAPI app, `backend/app/api/router.py` composes feature routers, and the backend keeps a deliberate split between API routes, auth/permissions, services, repositories, jobs, and ORM models.

## Product Summary

- HRIS core: employee records, org structure, manager relationships, employment status, compensation, and tenant-scoped lifecycle data.
- Performance platform: review cycles, goals, self reviews, review assignments, feedback requests, and calibration sessions.
- Integration hub: integration configs, mapping rules, queue/retry/process flows, logs, and support-friendly debugging behavior.

## Why Multi-Tenancy Is First-Class

Multi-tenancy is the main correctness constraint in this product shape. Every business entity except platform-only identity is tenant-owned, and the highest-risk bug class is accidental cross-tenant access. That is why tenant context is resolved once in `backend/app/core/auth.py`, every tenant-owned repository query includes `tenant_id`, and cross-tenant behavior is proven by route-level tests in `backend/tests/test_api.py`.

## Chosen Stack

- Backend: Python 3.12+, FastAPI, SQLAlchemy 2.x, Alembic, PostgreSQL, Pydantic v2, pytest, httpx
- Frontend: Next.js app router, React, TypeScript, Tailwind, TanStack React Query
- Infra: Docker Compose for local Postgres, demo seed script in `backend/scripts/seed_demo.py`

## Main Decisions

### 1. Modular monolith over microservices

Why it matters: the goal is learning backend product engineering, not spending the learning budget on distributed systems.

Options considered:

- Modular monolith with explicit layers
- Separate services per domain
- API app plus immediately separate worker service

Choice: modular monolith with a worker seam.

Why: the repo keeps auth, RBAC, tenant rules, and audit behavior centralized and reviewable while still isolating the background-processing boundary in `backend/app/jobs/integration_processor.py`.

### 2. Explicit request-resolved tenant context

Why it matters: hidden tenant derivation is a common source of data leaks.

Options considered:

- Resolve actor and tenant once per request from headers
- Infer tenant inside repositories
- Infer tenant from URL shape only

Choice: resolve once in `backend/app/core/auth.py` with `ActorContext`.

Why: services receive a typed actor/tenant object, which keeps permission and scoping decisions easy to audit.

### 3. Service and repository layers over direct ORM in routes

Why it matters: this product has state transitions and tenant-sensitive references, not just CRUD.

Options considered:

- Routes directly using ORM
- Services only
- Services plus repositories

Choice: services plus repositories.

Why: routes stay thin, services own business rules, and repositories own query shape and tenant filters.

### 4. Synchronous worker seam before real async infrastructure

Why it matters: the product needs jobs, retries, and logs now, but not the full operational cost of Celery or distributed workers yet.

Options considered:

- Add Celery/RQ immediately
- Process jobs in route handlers
- Keep processing callable from a route but isolate it in worker-style code

Choice: isolate processing in `backend/app/jobs/integration_processor.py` and call it from `IntegrationService.process_jobs`.

Why: this preserves a realistic upgrade path without burying execution logic inside HTTP code.
