from decimal import Decimal

from sqlalchemy import select

from app.models import Listing, PriceHistory
from app.schemas import RawListing
from app.services.dedup import upsert_listing


def _raw(avito_id: str, price: Decimal, **kwargs) -> RawListing:
    return RawListing(
        avito_id=avito_id,
        url=f"https://www.avito.ru/{avito_id}",
        title="iPhone 13",
        price=price,
        **kwargs,
    )


def test_upsert_creates_new_listing(db_session):
    listing, created = upsert_listing(db_session, _raw("abc123", Decimal("30000")))
    db_session.commit()

    assert created is True
    assert listing.id is not None
    assert db_session.execute(select(Listing)).scalars().all() == [listing]


def test_upsert_deduplicates_by_avito_id(db_session):
    upsert_listing(db_session, _raw("abc123", Decimal("30000")))
    db_session.commit()

    listing, created = upsert_listing(db_session, _raw("abc123", Decimal("28000")))
    db_session.commit()

    all_listings = db_session.execute(select(Listing)).scalars().all()
    assert created is False
    assert len(all_listings) == 1
    assert listing.price == Decimal("28000")


def test_upsert_records_price_history_on_change(db_session):
    upsert_listing(db_session, _raw("abc123", Decimal("30000")))
    db_session.commit()
    upsert_listing(db_session, _raw("abc123", Decimal("28000")))
    db_session.commit()
    upsert_listing(db_session, _raw("abc123", Decimal("28000")))
    db_session.commit()

    history = db_session.execute(select(PriceHistory)).scalars().all()
    assert [h.price for h in history] == [Decimal("30000"), Decimal("28000")]
