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
    redis_url: str = "redis://localhost:6379/2"

    listing_provider: str = "mock"
    restapp_api_key: str | None = None
    restapp_base_url: str = "https://api.rest-app.net"
    apify_api_token: str | None = None
    apify_actor_id: str | None = None
    search_cache_ttl_seconds: int = 120

    default_expected_costs: Decimal = Decimal("1000")
    market_lookback_days: int = 30
    collection_interval_seconds: int = 60

    # Auth
    jwt_secret_key: str = "dev-secret-change-me"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60 * 24 * 7

    # Price Engine (all coefficients configurable, per spec)
    expected_sale_factor: Decimal = Decimal("0.97")
    repair_cost_default: Decimal = Decimal("1000")
    desired_profit_default: Decimal = Decimal("5000")
    deal_score_weight_roi: Decimal = Decimal("0.6")
    deal_score_weight_liquidity: Decimal = Decimal("0.4")
    popular_model_liquidity_base: Decimal = Decimal("70")
    unpopular_model_liquidity_base: Decimal = Decimal("40")

    # IMEI checks
    imei_provider: str = "mock"
    imei_requests_per_hour: int = 20
    imei_org_api_key: str | None = None
    imei_org_base_url: str = "https://api.imei.org"

    # Notifications
    telegram_bot_token: str | None = None
    notification_check_interval_seconds: int = 300

    # Billing
    billing_provider: str = "null"

    # Compliance / GDPR / FZ-152
    store_raw_listing_content: bool = True

    # Rate limiting (in-process placeholder — replace with Redis/Nginx in production)
    rate_limit_enabled: bool = True
    rate_limit_per_minute: int = 100
    rate_limit_admin_per_minute: int = 30


@lru_cache
def get_settings() -> Settings:
    return Settings()
