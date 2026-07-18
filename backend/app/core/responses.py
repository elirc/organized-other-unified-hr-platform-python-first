"""Success and error envelope helpers for all HTTP responses.

This file is called by route handlers and application exception handlers.
It calls FastAPI response primitives and centralizes the agreed API contract.
A junior engineer often returns bare ORM objects from routes and makes the contract drift over time.
"""

from typing import Any

from fastapi.responses import JSONResponse


def success_response(data: Any) -> dict[str, Any]:
    """Return the standard success envelope."""

    return {"data": data}


def error_response(message: str, *, status_code: int, details: Any | None = None) -> JSONResponse:
    """Return the standard error envelope."""

    return JSONResponse(
        status_code=status_code,
        content={"error": {"message": message, "details": details}},
    )
