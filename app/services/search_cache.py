from __future__ import annotations

import hashlib
import json

import redis

from app.config import get_settings
from app.schemas import RawListing, SearchRequest

settings = get_settings()

_client: redis.Redis | None = None


def _get_client() -> redis.Redis:
    global _client
    if _client is None:
        _client = redis.Redis.from_url(settings.redis_url, decode_responses=True)
    return _client


def _cache_key(provider_name: str, params: SearchRequest) -> str:
    payload = json.dumps(params.model_dump(mode="json"), sort_keys=True)
    digest = hashlib.sha256(f"{provider_name}:{payload}".encode()).hexdigest()
    return f"search_cache:{digest}"


def get_cached_search(provider_name: str, params: SearchRequest) -> list[RawListing] | None:
    """Short-TTL cache of raw provider results keyed by filter params, so a
    burst of identical searches doesn't re-hit (and re-bill) the provider.
    Fails open (cache miss) if Redis is unreachable - caching is an
    optimization, not a hard dependency.
    """
    try:
        raw = _get_client().get(_cache_key(provider_name, params))
    except Exception:  # noqa: BLE001 - caching is best-effort, never fatal
        return None
    if raw is None:
        return None
    return [RawListing.model_validate(item) for item in json.loads(raw)]


def set_cached_search(provider_name: str, params: SearchRequest, listings: list[RawListing]) -> None:
    try:
        _get_client().set(
            _cache_key(provider_name, params),
            json.dumps([listing.model_dump(mode="json") for listing in listings]),
            ex=settings.search_cache_ttl_seconds,
        )
    except Exception:  # noqa: BLE001 - caching is best-effort, never fatal
        pass
