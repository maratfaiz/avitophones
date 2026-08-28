from app.checks.icloud import guess_icloud_status


def test_detects_locked_phrase():
    assert guess_icloud_status("Внимание, телефон в блоке, iCloud активирован") is True


def test_detects_clean_phrase():
    assert guess_icloud_status("iCloud чист, не в блоке, документы в наличии") is False


def test_unknown_when_no_signal():
    assert guess_icloud_status("Продаю телефон, всё работает") is None


def test_unknown_for_empty_text():
    assert guess_icloud_status(None) is None
    assert guess_icloud_status("") is None
