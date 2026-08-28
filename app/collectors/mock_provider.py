from __future__ import annotations

import datetime as dt
from decimal import Decimal

from app.models import SellerType
from app.schemas import RawListing, RawSeller, SearchRequest

MODELS = [
    ("iPhone", "iPhone 12"),
    ("iPhone", "iPhone 13"),
    ("iPhone", "iPhone 13 Pro"),
    ("iPhone", "iPhone 14"),
    ("Samsung", "Samsung Galaxy S22"),
    ("Samsung", "Samsung Galaxy S23 Ultra"),
    ("Xiaomi", "Xiaomi 13"),
    ("Google", "Google Pixel 7"),
]
CONDITIONS = [
    ("excellent", "как новый"),
    ("good", "рабочее состояние"),
    ("fair", "удовлетворительное состояние"),
    ("parts", "на запчасти"),
]
CITIES = ["Москва", "Санкт-Петербург", "Краснодар", "Екатеринбург"]


class MockProvider:
    """Deterministic in-memory listing generator used for local dev, demos
    and tests, so the pipeline can be exercised end-to-end without a paid
    third-party data provider or scraping avito.ru directly (see
    RestAppProvider/ApifyProvider/AvitoOfficialProvider for real
    integrations). Field shape mirrors what a real provider would return
    (brand/model split, condition_key enum) so the frontend prototype's
    data contract is satisfied identically by mock and real data.
    """

    def search(self, params: SearchRequest) -> list[RawListing]:
        limit = params.limit or 20
        base_price = params.price_min or Decimal("15000")

        results: list[RawListing] = []
        for i in range(limit):
            brand, model = MODELS[i % len(MODELS)]
            if params.model:
                brand, model = params.model, params.model
            chosen_city = params.city or CITIES[i % len(CITIES)]
            condition_key, condition_text = CONDITIONS[i % len(CONDITIONS)]

            price = base_price + Decimal(i * 137 % 5000)
            if params.price_max is not None:
                price = min(price, params.price_max)

            results.append(
                RawListing(
                    avito_id=f"mock-{model}-{chosen_city}-{i}".replace(" ", "_"),
                    url=f"https://www.avito.ru/mock/{i}",
                    title=f"{model}, {condition_text}",
                    description=(
                        f"Продаю {model}. {condition_text}. IMEI на фото в настройках."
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
                    brand=brand,
                    model=model,
                    storage_gb=params.storage_gb or [64, 128, 256][i % 3],
                    color=["черный", "белый", "графит"][i % 3],
                    condition=condition_text,
                    condition_key=condition_key,
                    images=[f"https://images.avito.st/mock/{i}.jpg"],
                    delivery_available=bool(i % 2),
                    posted_at=dt.datetime.now(dt.UTC) - dt.timedelta(hours=i),
                    raw_data={"mock_index": i},
                )
            )
        return results
