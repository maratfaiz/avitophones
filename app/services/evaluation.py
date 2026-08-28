from __future__ import annotations

from sqlalchemy.orm import Session

from app.checks.icloud import guess_icloud_status
from app.checks.imei import extract_imei, verify_imei
from app.checks.ocr import extract_text_from_images
from app.config import get_settings
from app.models import Listing, ListingCheck
from app.services.market import estimate_market_price
from app.services.profit import calculate_profit
from app.services.scoring import score_listing

settings = get_settings()

POPULAR_MODELS = {
    "iPhone 12",
    "iPhone 13",
    "iPhone 13 Pro",
    "iPhone 14",
    "Samsung Galaxy S22",
    "Samsung Galaxy S23 Ultra",
}
GOOD_CONDITION_KEYWORDS = ["как новый", "без дефектов", "идеал"]
BAD_CONDITION_KEYWORDS = ["трещин", "скол", "вмятин", "разбит", "не работает"]


def _text_flag(text: str | None, good_kw: list[str], bad_kw: list[str]) -> bool | None:
    if not text:
        return None
    lowered = text.lower()
    if any(kw in lowered for kw in bad_kw):
        return False
    if any(kw in lowered for kw in good_kw):
        return True
    return None


def evaluate_listing(db: Session, listing: Listing) -> ListingCheck:
    """Runs the OCR/IMEI/iCloud checks, scoring and profit calculation for a
    single listing, and upserts the result into `listing_checks`. This is
    the pure orchestration logic used both by the async Celery task and by
    tests (no Celery/broker required to exercise it).
    """
    text = " ".join(filter(None, [listing.title, listing.description]))

    ocr_text = extract_text_from_images(listing.images or [])
    imei = extract_imei(ocr_text) or extract_imei(text)
    imei_valid = verify_imei(imei)
    icloud_locked = guess_icloud_status(ocr_text) if ocr_text else guess_icloud_status(text)

    body_condition_ok = _text_flag(text, GOOD_CONDITION_KEYWORDS, BAD_CONDITION_KEYWORDS)
    popular_model = listing.model in POPULAR_MODELS if listing.model else None

    market_price = estimate_market_price(db, listing)
    profit = calculate_profit(
        market_price=market_price,
        listing_price=listing.price,
        expenses=settings.default_expected_costs,
    )

    price_below_market = None if market_price is None else listing.price < market_price

    result = score_listing(
        price_below_market=price_below_market,
        popular_model=popular_model,
        body_condition_ok=body_condition_ok,
        screen_original=None,
        battery_health=None,
        face_id_ok=None,
        camera_ok=None,
        network_ok=None,
        imei_valid=imei_valid,
        icloud_locked=icloud_locked,
        seller_ok=None,
        condition_text=listing.condition,
    )

    check = listing.check
    if check is None:
        check = ListingCheck(listing_id=listing.id)
        db.add(check)

    check.has_photos = listing.has_photos
    check.imei_valid = imei_valid
    check.icloud_locked = icloud_locked
    check.score = result.score
    check.critical_fail = result.critical_fail
    check.issues = result.issues
    check.market_price_estimate = market_price
    check.max_buy_price = profit.max_buy_price if profit else None
    check.expected_profit = profit.expected_profit if profit else None

    db.flush()
    return check
