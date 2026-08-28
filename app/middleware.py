from __future__ import annotations

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

from app.config import get_settings
from app.services.rate_limiter import SlidingWindowLimiter

settings = get_settings()


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Caps requests per minute per client, stricter under /api/v1/admin.
    Disabled via RATE_LIMIT_ENABLED=false (the test suite does this - see
    conftest.py - so thousands of test requests in one process don't trip
    it; SlidingWindowLimiter itself is unit-tested directly).
    """

    def __init__(self, app) -> None:
        super().__init__(app)
        self._limiter = SlidingWindowLimiter(window_seconds=60)

    @staticmethod
    def _limit_for(path: str) -> int:
        if path.startswith("/api/v1/admin"):
            return settings.rate_limit_admin_per_minute
        return settings.rate_limit_per_minute

    @staticmethod
    def _client_key(request: Request) -> str:
        auth = request.headers.get("authorization")
        if auth:
            return auth
        client = request.client
        return client.host if client else "unknown"

    async def dispatch(self, request: Request, call_next):
        if not settings.rate_limit_enabled:
            return await call_next(request)

        limit = self._limit_for(request.url.path)
        key = self._client_key(request)
        if not self._limiter.allow(key, limit):
            return JSONResponse(status_code=429, content={"detail": "Rate limit exceeded"})

        return await call_next(request)
