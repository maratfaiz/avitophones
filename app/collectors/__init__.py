from __future__ import annotations

from app.collectors.base import ListingProvider
from app.collectors.mock_provider import MockProvider
from app.collectors.restapp_provider import RestAppProvider
from app.config import get_settings

settings = get_settings()


def get_provider() -> ListingProvider:
    if settings.listing_provider == "restapp":
        return RestAppProvider()
    return MockProvider()
