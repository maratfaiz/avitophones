from decimal import Decimal

from app.services.profit import calculate_profit


def test_profit_calculation_matches_documented_example():
    result = calculate_profit(
        market_price=Decimal("35000"),
        listing_price=Decimal("28000"),
        expenses=Decimal("1500"),
    )
    assert result is not None
    assert result.expected_profit == Decimal("5500")


def test_max_buy_price_accounts_for_desired_profit_and_expenses():
    result = calculate_profit(
        market_price=Decimal("35000"),
        listing_price=Decimal("29000"),
        expenses=Decimal("1000"),
        desired_profit=Decimal("5000"),
    )
    assert result is not None
    assert result.max_buy_price == Decimal("29000")


def test_returns_none_without_market_price():
    result = calculate_profit(market_price=None, listing_price=Decimal("10000"))
    assert result is None


def test_negative_profit_when_price_above_market():
    result = calculate_profit(market_price=Decimal("20000"), listing_price=Decimal("25000"))
    assert result is not None
    assert result.expected_profit < 0
