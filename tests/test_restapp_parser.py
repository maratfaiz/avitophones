from decimal import Decimal

from app.collectors.restapp_provider import parse_restapp_response

SAMPLE_RESPONSE = {
    "items": [
        {
            "id": 987654321,
            "url": "https://www.avito.ru/moskva/telefony/iphone_13_pro_128gb_987654321",
            "title": "Apple iPhone 13 Pro 128GB, графит",
            "description": "Телефон как новый",
            "price": 30000,
            "currency": "RUB",
            "city": "Москва",
            "date_published": "2026-08-27T14:20:00+03:00",
            "images": ["https://images.avito.st/640x480/abcdef123.jpg"],
            "delivery": True,
            "params": {
                "model": "iPhone 13 Pro",
                "storage": 128,
                "color": "Graphite",
                "condition": "Как новый",
            },
            "seller": {
                "id": "seller123",
                "name": "Иван Иванов",
                "is_business": False,
                "rating": 4.8,
                "reviews_count": 12,
            },
        },
        {
            # missing price -> should be skipped, not raise
            "id": "111",
            "title": "Broken item",
        },
    ]
}


def test_parses_known_fields():
    listings = parse_restapp_response(SAMPLE_RESPONSE)
    assert len(listings) == 1

    listing = listings[0]
    assert listing.avito_id == "987654321"
    assert listing.price == Decimal("30000")
    assert listing.model == "iPhone 13 Pro"
    assert listing.storage_gb == 128
    assert listing.seller is not None
    assert listing.seller.avito_seller_id == "seller123"


def test_handles_empty_payload_gracefully():
    assert parse_restapp_response({}) == []
