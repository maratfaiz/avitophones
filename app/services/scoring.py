from __future__ import annotations

from dataclasses import dataclass, field

CRITICAL_CONDITIONS = {"разбит", "после воды", "не включается", "не подлежит ремонту"}


@dataclass
class ScoreResult:
    score: int
    max_score: int
    critical_fail: bool
    issues: list[str] = field(default_factory=list)


def _point(value: bool | None, issue: str, issues: list[str]) -> int:
    if value is None:
        return 0
    if value:
        return 1
    issues.append(issue)
    return -1


def score_listing(
    *,
    price_below_market: bool | None,
    popular_model: bool | None,
    body_condition_ok: bool | None,
    screen_original: bool | None,
    battery_health: int | None,
    face_id_ok: bool | None,
    camera_ok: bool | None,
    network_ok: bool | None,
    imei_valid: bool | None,
    icloud_locked: bool | None,
    seller_ok: bool | None,
    condition_text: str | None = None,
) -> ScoreResult:
    """10-point style checklist scoring, per the perekup evaluation model:
    each criterion contributes +1 / 0 / -1, and a critical defect (iCloud
    lock, water damage, etc.) caps the total at 0 regardless of the rest.
    """
    issues: list[str] = []

    battery_ok: bool | None
    if battery_health is None:
        battery_ok = None
    elif battery_health >= 90:
        battery_ok = True
    elif battery_health >= 80:
        battery_ok = None
    else:
        battery_ok = False

    icloud_ok = None if icloud_locked is None else not icloud_locked

    points = [
        _point(price_below_market, "цена не ниже рынка", issues),
        _point(popular_model, "малопопулярная модель", issues),
        _point(body_condition_ok, "дефекты корпуса/стекла", issues),
        _point(screen_original, "экран неоригинальный/с проблемами", issues),
        _point(battery_ok, "низкий износ аккумулятора", issues),
        _point(face_id_ok, "Face ID/Touch ID не работает", issues),
        _point(camera_ok, "проблема с камерой", issues),
        _point(network_ok, "проблема с сетью/Wi-Fi/Bluetooth", issues),
        _point(imei_valid, "IMEI не подтверждён", issues),
        _point(icloud_ok, "обнаружена iCloud-блокировка", issues),
        _point(seller_ok, "подозрительный продавец", issues),
    ]

    score = sum(points)
    max_score = len(points)

    critical_fail = bool(icloud_locked) or bool(
        condition_text and any(kw in condition_text.lower() for kw in CRITICAL_CONDITIONS)
    )
    if critical_fail:
        score = min(score, 0)
        if "критический дефект / блокировка" not in issues:
            issues.append("критический дефект / блокировка")

    return ScoreResult(score=score, max_score=max_score, critical_fail=critical_fail, issues=issues)
