from __future__ import annotations

from app.schemas import RawListing, SearchRequest


class AvitoOfficialProvider:
    """Avito's official Partner/Pro API only exposes an advertiser's own
    listings, campaign management and statistics - it has no endpoint for
    searching third-party listings. This adapter exists to complete the
    ListingProvider Strategy and document that gap; it raises until/unless
    Avito ships a public search API. Use RestAppProvider, ApifyProvider, or
    MockProvider for actual data.
    """

    def search(self, params: SearchRequest) -> list[RawListing]:
        raise NotImplementedError(
            "Avito's official API does not expose search over third-party "
            "listings; select LISTING_PROVIDER=restapp, apify, or mock instead."
        )
