from __future__ import annotations

from typing import Protocol

from app.schemas import RawListing, SearchRequest


class ListingProvider(Protocol):
    """Anything that can turn a search request into a batch of raw listings.

    Kept as a thin protocol so the real data source (a licensed provider
    like rest-app.net/Apify, or the deterministic mock used in dev/tests)
    can be swapped without touching the collection pipeline.
    """

    def search(self, params: SearchRequest) -> list[RawListing]: ...
