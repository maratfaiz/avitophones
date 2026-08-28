from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Listing
from app.schemas import ChecklistItemOut, DealOut, ListingDetailOut, PriceEngineOut
from app.services.price_engine import compute_price_engine
from app.services.text_risk import get_text_analyzer

router = APIRouter(prefix="/api/v1/deal", tags=["deal"])

_CRITICAL_TEXT_RISKS = {"risk:WaterDamage", "risk:ActivationLock", "risk:NotWorking"}

_CHECKLIST_LABELS = [
    ("screen", "Экран оригинальный"),
    ("battery", "Аккумулятор оригинальный"),
    ("imei", "IMEI совпадает"),
    ("icloud", "iCloud/Google аккаунт отключен"),
    ("cameras", "Камеры оригинальные"),
    ("speakers", "Динамики оригинальные"),
]


def _build_checklist(listing: Listing) -> list[ChecklistItemOut]:
    check = listing.check
    values = {
        "screen": check.screen_original if check else None,
        "battery": (check.battery_health >= 90) if check and check.battery_health is not None else None,
        "imei": check.imei_valid if check else None,
        "icloud": (not check.icloud_locked) if check and check.icloud_locked is not None else None,
        "cameras": check.camera_ok if check else None,
        "speakers": check.network_ok if check else None,
    }
    return [ChecklistItemOut(key=key, label=label, ok=values[key]) for key, label in _CHECKLIST_LABELS]


@router.get("/{listing_id}", response_model=DealOut)
def get_deal(listing_id: int, db: Session = Depends(get_db)) -> DealOut:
    """Everything a perekup needs to decide on one listing: the listing
    itself, the 6-item verification checklist, text-derived risk flags and
    likely reason for the price, and the full Price Engine breakdown
    (Market Price, Expected Sale Price, Maximum Buy Price, Deal Score,
    Liquidity Score).
    """
    listing = db.get(Listing, listing_id)
    if listing is None:
        raise HTTPException(status_code=404, detail="Listing not found")

    text = " ".join(filter(None, [listing.title, listing.description]))
    text_result = get_text_analyzer().analyze(text)

    critical_risk = bool(listing.check and listing.check.critical_fail) or bool(
        _CRITICAL_TEXT_RISKS & set(text_result.risks)
    )
    price_engine = compute_price_engine(db, listing, critical_risk=critical_risk)

    base = ListingDetailOut.model_validate(listing)
    return DealOut(
        **base.model_dump(),
        price_engine=PriceEngineOut(
            market_price=price_engine.market_price,
            expected_sale_price=price_engine.expected_sale_price,
            maximum_buy_price=price_engine.maximum_buy_price,
            deal_score=price_engine.deal_score,
            liquidity_score=price_engine.liquidity_score,
        ),
        risks=text_result.risks,
        reason=text_result.reason_label,
        checklist=_build_checklist(listing),
    )
