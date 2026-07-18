"""Application-level exceptions used to keep API failure envelopes consistent.

This file is called by services and exception handlers.
It calls no external systems; it only carries structured error data upward.
A junior engineer often raises raw HTTP exceptions inside services, which leaks transport concerns into business logic.
"""

from typing import Any


class AppError(Exception):
    """Structured exception for controlled failures."""

    def __init__(self, message: str, *, status_code: int = 400, details: Any | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.details = details
