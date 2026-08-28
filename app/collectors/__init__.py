from __future__ import annotations

from app.collectors.apify_provider import ApifyProvider
from app.collectors.avito_official_provider import AvitoOfficialProvider
from app.collectors.base import ListingProvider
from app.collectors.mock_provider import MockProvider
from app.collectors.restapp_provider import RestAppProvider
from app.config import get_settings

settings = get_settings()

_PROVIDERS: dict[str, type] = {
    "restapp": RestAppProvider,
    "apify": ApifyProvider,
    "avito_official": AvitoOfficialProvider,
    "mock": MockProvider,
}


def get_provider() -> ListingProvider:
    provider_cls = _PROVIDERS.get(settings.listing_provider, MockProvider)
    return provider_cls()
