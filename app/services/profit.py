from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal


@dataclass
class ProfitResult:
    market_price: Decimal
    max_buy_price: Decimal
    expected_profit: Decimal
    margin_pct: Decimal


def calculate_profit(
    *,
    market_price: Decimal | None,
    listing_price: Decimal,
    expenses: Decimal = Decimal("0"),
    desired_profit: Decimal = Decimal("0"),
) -> ProfitResult | None:
    """Implements the documented formulas:

    max_buy_price   = market_price - desired_profit - expenses
    expected_profit = market_price - listing_price - expenses

    Returns None when no market price could be estimated (e.g. not enough
    comparable listings yet), so callers can show "not enough data" instead
    of a bogus number.
    """
    if market_price is None:
        return None

    max_buy_price = market_price - desired_profit - expenses
    expected_profit = market_price - listing_price - expenses
    margin_pct = (expected_profit / listing_price * 100) if listing_price else Decimal("0")

    return ProfitResult(
        market_price=market_price,
        max_buy_price=max_buy_price,
        expected_profit=expected_profit,
        margin_pct=margin_pct.quantize(Decimal("0.01")),
    )
