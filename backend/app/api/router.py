"""Top-level API router that composes feature route modules.

This file is called by app startup.
It calls feature routers so the entrypoint stays thin and discoverable.
A junior engineer often lets main.py accumulate every route import, which makes request flow harder to trace.
"""

from fastapi import APIRouter

from app.api.routes import demo, employees, integration_ops, review_cycles

api_router = APIRouter(prefix="/api")
api_router.include_router(demo.router, tags=["demo"])
api_router.include_router(employees.router, tags=["employees"])
api_router.include_router(review_cycles.router, tags=["review-cycles"])
api_router.include_router(integration_ops.router, tags=["integration-ops"])
