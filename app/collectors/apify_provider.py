from __future__ import annotations

from app.schemas import RawListing, SearchRequest


class ApifyProvider:
    """Integration skeleton for an Apify Avito-scraper Actor
    (apify.com store has ready-made Avito actors returning listing +
    seller phone data). Requires an Apify API token and actor id.
    """

    def __init__(self, actor_id: str | None = None, api_token: str | None = None) -> None:
        self.actor_id = actor_id
        self.api_token = api_token

    def search(self, params: SearchRequest) -> list[RawListing]:
        raise NotImplementedError(
            "ApifyProvider is a placeholder: wire up a real Apify actor run "
            "(POST /v2/acts/{actor_id}/run-sync-get-dataset-items) and map its "
            "output onto RawListing before selecting LISTING_PROVIDER=apify."
        )
