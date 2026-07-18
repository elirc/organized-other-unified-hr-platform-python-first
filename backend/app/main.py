"""FastAPI application entrypoint and global exception handling.

This file is called by the ASGI server and tests.
It calls route registration and envelope-aware exception handlers.
A junior engineer often lets framework defaults leak inconsistent error shapes across the API.
"""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError

from app.api.router import api_router
from app.core.exceptions import AppError
from app.core.responses import error_response


def create_app() -> FastAPI:
    """Create the FastAPI application."""

    app = FastAPI(title="Unified HR Platform")
    app.include_router(api_router)

    @app.exception_handler(AppError)
    async def app_error_handler(_: Request, exc: AppError):  # type: ignore[override]
        return error_response(exc.message, status_code=exc.status_code, details=exc.details)

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(_: Request, exc: RequestValidationError):  # type: ignore[override]
        return error_response("Validation failed", status_code=422, details=exc.errors())

    return app


app = create_app()
