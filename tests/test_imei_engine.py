from app.services.imei_engine import luhn_valid, tier1_heuristic_check


def test_luhn_valid_for_real_imei():
    assert luhn_valid("490154203237518") is True


def test_luhn_invalid_for_made_up_number():
    assert luhn_valid("123456789012345") is False


def test_luhn_invalid_for_wrong_length():
    assert luhn_valid("12345") is False


def test_tier1_check_flags_bad_format():
    result = tier1_heuristic_check("abc")
    assert result["format_valid"] is False
    assert result["checksum_valid"] is False


def test_tier1_check_passes_valid_imei():
    result = tier1_heuristic_check("490154203237518")
    assert result["format_valid"] is True
    assert result["checksum_valid"] is True
