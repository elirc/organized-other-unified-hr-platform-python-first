"""Application settings and environment-driven configuration.

This file is called by app startup, DB session setup, and scripts.
It calls pydantic-settings to resolve typed configuration.
A junior engineer often gets environment defaults wrong and accidentally points tests at a real database.
"""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed settings for runtime, tests, and local development."""

    app_name: str = "Unified HR Platform"
    environment: str = "development"
    database_url: str = "postgresql+psycopg://unified_hr:unified_hr@localhost:5432/unified_hr"

    model_config = SettingsConfigDict(env_prefix="APP_", case_sensitive=False)


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings."""

    return Settings()
