from app.checks.imei import extract_imei, verify_imei


def test_extract_imei_from_text():
    assert extract_imei("Вот IMEI: 356789102345678, звоните") == "356789102345678"


def test_extract_imei_returns_none_when_absent():
    assert extract_imei("Продаю телефон в идеале") is None


def test_verify_imei_valid_format():
    assert verify_imei("356789102345678") is True


def test_verify_imei_invalid_format():
    assert verify_imei("12345") is False


def test_verify_imei_none_when_not_found():
    assert verify_imei(None) is None
