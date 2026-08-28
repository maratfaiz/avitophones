from __future__ import annotations

import datetime as dt
from decimal import Decimal
from typing import Any

import httpx

from app.config import get_settings
from app.models import SellerType
from app.schemas import RawListing, RawSeller, SearchRequest

settings = get_settings()


def parse_restapp_response(payload: dict[str, Any]) -> list[RawListing]:
    """Parse a rest-app.net-style search response into RawListing objects.

    Third-party providers are not guaranteed to return a perfectly stable
    schema, so a malformed/incomplete item is skipped rather than raising -
    the caller should keep processing the rest of the batch.
    """
    items = payload.get("items") or payload.get("results") or []
    parsed: list[RawListing] = []

    for item in items:
        try:
            avito_id = str(item["id"])
            price = Decimal(str(item["price"]))
        except (KeyError, TypeError, ValueError, ArithmeticError):
            continue

        seller_raw = item.get("seller") or {}
        seller = None
        if seller_raw.get("id"):
            seller = RawSeller(
                avito_seller_id=str(seller_raw["id"]),
                seller_type=SellerType.business if seller_raw.get("is_business") else SellerType.individual,
                name=seller_raw.get("name"),
                rating=Decimal(str(seller_raw["rating"])) if seller_raw.get("rating") is not None else None,
                reviews_count=seller_raw.get("reviews_count"),
            )

        posted_at = None
        if item.get("date_published"):
            try:
                posted_at = dt.datetime.fromisoformat(item["date_published"])
            except ValueError:
                posted_at = None

        params = item.get("params") or {}

        parsed.append(
            RawListing(
                avito_id=avito_id,
                url=item.get("url", ""),
                title=item.get("title", ""),
                description=item.get("description"),
                category=item.get("category"),
                price=price,
                currency=item.get("currency", "RUB"),
                city=item.get("city") or item.get("location"),
                region=item.get("region"),
                seller=seller,
                model=params.get("model") or item.get("model"),
                storage_gb=params.get("storage") or params.get("memory"),
                color=params.get("color"),
                condition=params.get("condition"),
                images=item.get("images", []),
                delivery_available=bool(item.get("delivery")),
                posted_at=posted_at,
                raw_data=item,
            )
        )
    return parsed


class RestAppProvider:
    """Integration with a licensed third-party Avito data provider (e.g.
    rest-app.net or Apify's Avito actor).

    Directly scraping avito.ru is against its Terms of Service and
    robots.txt; production deployments should go through a provider like
    this one instead of raw HTML/mobile-API scraping.
    """

    def __init__(self, base_url: str | None = None, api_key: str | None = None) -> None:
        self.base_url = base_url or settings.restapp_base_url
        self.api_key = api_key or settings.restapp_api_key

    def search(self, params: SearchRequest) -> list[RawListing]:
        if not self.api_key:
            raise RuntimeError("RESTAPP_API_KEY is not configured")

        query = {
            "city": params.city,
            "query": params.model,
            "price_min": params.price_min,
            "price_max": params.price_max,
            "limit": params.limit,
        }
        response = httpx.get(
            f"{self.base_url}/v1/search",
            params={k: v for k, v in query.items() if v is not None},
            headers={"Authorization": f"Bearer {self.api_key}"},
            timeout=30,
        )
        response.raise_for_status()
        return parse_restapp_response(response.json())
