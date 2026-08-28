from app.services.scoring import score_listing


def test_all_positive_gives_max_score():
    result = score_listing(
        price_below_market=True,
        popular_model=True,
        body_condition_ok=True,
        screen_original=True,
        battery_health=95,
        face_id_ok=True,
        camera_ok=True,
        network_ok=True,
        imei_valid=True,
        icloud_locked=False,
        seller_ok=True,
    )
    assert result.score == result.max_score
    assert not result.critical_fail
    assert result.issues == []


def test_icloud_lock_forces_critical_fail_even_with_good_phone():
    result = score_listing(
        price_below_market=True,
        popular_model=True,
        body_condition_ok=True,
        screen_original=True,
        battery_health=95,
        face_id_ok=True,
        camera_ok=True,
        network_ok=True,
        imei_valid=True,
        icloud_locked=True,
        seller_ok=True,
    )
    assert result.critical_fail
    assert result.score <= 0
    assert any("iCloud" in issue for issue in result.issues)


def test_water_damage_condition_text_forces_critical_fail():
    result = score_listing(
        price_below_market=True,
        popular_model=True,
        body_condition_ok=None,
        screen_original=None,
        battery_health=None,
        face_id_ok=None,
        camera_ok=None,
        network_ok=None,
        imei_valid=None,
        icloud_locked=None,
        seller_ok=None,
        condition_text="После воды, не включается",
    )
    assert result.critical_fail
    assert result.score <= 0


def test_unknown_values_are_neutral():
    result = score_listing(
        price_below_market=None,
        popular_model=None,
        body_condition_ok=None,
        screen_original=None,
        battery_health=None,
        face_id_ok=None,
        camera_ok=None,
        network_ok=None,
        imei_valid=None,
        icloud_locked=None,
        seller_ok=None,
    )
    assert result.score == 0
    assert not result.critical_fail


def test_low_battery_counts_as_negative():
    result = score_listing(
        price_below_market=None,
        popular_model=None,
        body_condition_ok=None,
        screen_original=None,
        battery_health=60,
        face_id_ok=None,
        camera_ok=None,
        network_ok=None,
        imei_valid=None,
        icloud_locked=None,
        seller_ok=None,
    )
    assert result.score == -1
