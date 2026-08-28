from fastapi import APIRouter

from app.api import admin, billing, deal, imei, listings, notifications, search, stats, user
from app.api import filters as filters_api

api_router = APIRouter()
api_router.include_router(search.router)
api_router.include_router(listings.router)
api_router.include_router(filters_api.router)
api_router.include_router(stats.router)
api_router.include_router(user.router)
api_router.include_router(notifications.router)
api_router.include_router(deal.router)
api_router.include_router(imei.router)
api_router.include_router(billing.router)
api_router.include_router(admin.router)
