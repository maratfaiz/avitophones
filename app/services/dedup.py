from __future__ import annotations

import datetime as dt

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import Listing, ListingStatus, PriceHistory, Seller
from app.schemas import RawListing
from app.services.condition import classify_condition

settings = get_settings()


def _get_or_create_seller(db: Session, raw: RawListing) -> Seller | None:
    if raw.seller is None:
        return None

    seller = db.execute(
        select(Seller).where(Seller.avito_seller_id == raw.seller.avito_seller_id)
    ).scalar_one_or_none()

    if seller is None:
        seller = Seller(
            avito_seller_id=raw.seller.avito_seller_id,
            seller_type=raw.seller.seller_type.value,
            name=raw.seller.name,
            registration_date=raw.seller.registration_date,
            rating=raw.seller.rating,
            reviews_count=raw.seller.reviews_count or 0,
        )
        db.add(seller)
        db.flush()
    else:
        seller.name = raw.seller.name or seller.name
        seller.rating = raw.seller.rating if raw.seller.rating is not None else seller.rating
        seller.reviews_count = raw.seller.reviews_count or seller.reviews_count

    return seller


def upsert_listing(db: Session, raw: RawListing) -> tuple[Listing, bool]:
    """Insert or update a listing keyed by `avito_id` (the source's stable
    identifier), and append a PriceHistory row whenever the price changes.
    Returns (listing, created).
    """
    seller = _get_or_create_seller(db, raw)

    listing = db.execute(select(Listing).where(Listing.avito_id == raw.avito_id)).scalar_one_or_none()
    created = listing is None

    if listing is None:
        listing = Listing(avito_id=raw.avito_id)
        db.add(listing)

    price_changed = created or listing.price != raw.price

    listing.url = raw.url
    listing.title = raw.title
    listing.category = raw.category
    listing.price = raw.price
    listing.currency = raw.currency
    listing.city = raw.city
    listing.region = raw.region
    listing.seller_id = seller.id if seller else None
    listing.brand = raw.brand
    listing.model = raw.model
    listing.storage_gb = raw.storage_gb
    listing.color = raw.color
    listing.condition = raw.condition
    listing.condition_key = raw.condition_key or classify_condition(raw.condition)
    listing.has_photos = bool(raw.images)
    listing.delivery_available = raw.delivery_available
    listing.status = ListingStatus.active.value
    listing.posted_at = raw.posted_at
    listing.scraped_at = dt.datetime.now(dt.UTC)

    # FZ-152/GDPR feature flag: when disabled, don't persist raw listing
    # text/photos/source payload - only the structured fields above.
    if settings.store_raw_listing_content:
        listing.description = raw.description
        listing.images = raw.images
        listing.raw_data = raw.raw_data
    else:
        listing.description = None
        listing.images = []
        listing.raw_data = {}

    db.flush()

    if price_changed:
        db.add(PriceHistory(listing_id=listing.id, price=raw.price))

    return listing, created
