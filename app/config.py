from __future__ import annotations

from decimal import Decimal
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    database_url: str = "postgresql+psycopg2://avito:avito@localhost:5432/avitophones"

    celery_broker_url: str = "redis://localhost:6379/0"
    celery_result_backend: str = "redis://localhost:6379/1"
    celery_task_always_eager: bool = False

    listing_provider: str = "mock"
    restapp_api_key: str | None = None
    restapp_base_url: str = "https://api.rest-app.net"

    default_expected_costs: Decimal = Decimal("1000")
    market_lookback_days: int = 30
    collection_interval_seconds: int = 60


@lru_cache
def get_settings() -> Settings:
    return Settings()
