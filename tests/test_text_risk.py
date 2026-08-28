from app.services.text_risk import KeywordTextAnalyzer

analyzer = KeywordTextAnalyzer()


def test_detects_water_damage_and_quick_sale_reason():
    result = analyzer.analyze("Продаю срочно, был после воды, но работает нормально")
    assert "risk:WaterDamage" in result.risks
    assert result.reason == "reason:QuickSale"
    assert result.reason_label


def test_detects_multiple_risks():
    result = analyzer.analyze("Экран меняли, есть трещина на корпусе, нет коробки")
    assert set(result.risks) == {"risk:ScreenReplaced", "risk:Cracked", "risk:NoBox"}


def test_clean_text_has_no_risks_or_reason():
    result = analyzer.analyze("Продаю телефон в отличном состоянии, полный комплект")
    assert result.risks == []
    assert result.reason is None


def test_empty_text_returns_empty_result():
    result = analyzer.analyze(None)
    assert result.risks == []
    assert result.reason is None
