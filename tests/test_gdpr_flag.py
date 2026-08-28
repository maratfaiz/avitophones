from decimal import Decimal

from app.schemas import RawListing
from app.services import dedup
from app.services.dedup import upsert_listing


def _raw(avito_id: str) -> RawListing:
    return RawListing(
        avito_id=avito_id,
        url=f"https://www.avito.ru/{avito_id}",
        title="iPhone 13",
        description="Полное описание объявления с подробностями",
        price=Decimal("30000"),
        images=["https://images.avito.st/a.jpg"],
        raw_data={"source": "test"},
    )


def test_raw_content_persisted_by_default(db_session):
    listing, _ = upsert_listing(db_session, _raw("g1"))
    assert listing.description == "Полное описание объявления с подробностями"
    assert listing.images == ["https://images.avito.st/a.jpg"]
    assert listing.raw_data == {"source": "test"}


def test_raw_content_blanked_when_storage_disabled(db_session, monkeypatch):
    monkeypatch.setattr(dedup.settings, "store_raw_listing_content", False)

    listing, _ = upsert_listing(db_session, _raw("g2"))

    assert listing.description is None
    assert listing.images == []
    assert listing.raw_data == {}
