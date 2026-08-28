from __future__ import annotations

from fastapi import FastAPI
from fastapi.openapi.docs import get_swagger_ui_html

from app.api import api_router
from app.middleware import RateLimitMiddleware

app = FastAPI(title="AvitoPhones API", version="0.1.0")
app.add_middleware(RateLimitMiddleware)
app.include_router(api_router)


@app.get("/healthz", tags=["system"])
def healthz() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api-docs", include_in_schema=False)
def api_docs():
    return get_swagger_ui_html(openapi_url=app.openapi_url, title=f"{app.title} - Swagger UI")
