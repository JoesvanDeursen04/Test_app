"""
Centralized application settings, loaded from environment variables / .env.

Only the new auth-related settings live here for now; DATABASE_URL is read
directly in database.py to keep the DB bootstrap import-light. Feel free to
consolidate both under this Settings class later if you'd rather have one
single source of truth.
"""
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    jwt_secret_key: str = "change-me-in-production"  # ALWAYS override via .env
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24 * 7  # 7 days: trackside managers shouldn't get logged out mid-weekend

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings()
