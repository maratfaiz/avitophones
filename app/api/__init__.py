from fastapi import APIRouter

from app.api import alerts, filters, listings, search, stats

api_router = APIRouter()
api_router.include_router(search.router)
api_router.include_router(listings.router)
api_router.include_router(filters.router)
api_router.include_router(alerts.router)
api_router.include_router(stats.router)
