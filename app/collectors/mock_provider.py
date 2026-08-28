from __future__ import annotations

import datetime as dt
from decimal import Decimal

from app.models import SellerType
from app.schemas import RawListing, RawSeller, SearchRequest

MODELS = [
    "iPhone 12",
    "iPhone 13",
    "iPhone 13 Pro",
    "iPhone 14",
    "Samsung Galaxy S22",
    "Samsung Galaxy S23 Ultra",
]
CONDITIONS = ["как новый", "рабочее состояние", "мелкие царапины", "требует ремонта"]
CITIES = ["Москва", "Санкт-Петербург", "Краснодар", "Екатеринбург"]


class MockProvider:
    """Deterministic in-memory listing generator used for local dev, demos
    and tests, so the pipeline can be exercised end-to-end without a paid
    third-party data provider or scraping avito.ru directly (see
    RestAppProvider for a real integration).
    """

    def search(self, params: SearchRequest) -> list[RawListing]:
        limit = params.limit or 20
        base_price = params.price_min or Decimal("15000")

        results: list[RawListing] = []
        for i in range(limit):
            chosen_model = params.model or MODELS[i % len(MODELS)]
            chosen_city = params.city or CITIES[i % len(CITIES)]

            price = base_price + Decimal(i * 137 % 5000)
            if params.price_max is not None:
                price = min(price, params.price_max)

            results.append(
                RawListing(
                    avito_id=f"mock-{chosen_model}-{chosen_city}-{i}".replace(" ", "_"),
                    url=f"https://www.avito.ru/mock/{i}",
                    title=f"{chosen_model}, {CONDITIONS[i % len(CONDITIONS)]}",
                    description=(
                        f"Продаю {chosen_model}. {CONDITIONS[i % len(CONDITIONS)]}. "
                        "IMEI на фото в настройках."
                    ),
                    category="Телефоны",
                    price=price,
                    city=chosen_city,
                    region=chosen_city,
                    seller=RawSeller(
                        avito_seller_id=f"seller-{i % 7}",
                        seller_type=SellerType.individual if i % 3 else SellerType.business,
                        name=f"Продавец {i % 7}",
                        rating=Decimal("4.5"),
                        reviews_count=i % 20,
                    ),
                    model=chosen_model,
                    storage_gb=params.storage_gb or [64, 128, 256][i % 3],
                    color=["черный", "белый", "графит"][i % 3],
                    condition=CONDITIONS[i % len(CONDITIONS)],
                    images=[f"https://images.avito.st/mock/{i}.jpg"],
                    delivery_available=bool(i % 2),
                    posted_at=dt.datetime.now(dt.UTC) - dt.timedelta(hours=i),
                    raw_data={"mock_index": i},
                )
            )
        return results
