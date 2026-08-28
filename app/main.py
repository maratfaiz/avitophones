from __future__ import annotations

from fastapi import FastAPI

from app.api import api_router

app = FastAPI(title="AvitoPhones API", version="0.1.0")
app.include_router(api_router)


@app.get("/healthz", tags=["system"])
def healthz() -> dict[str, str]:
    return {"status": "ok"}
