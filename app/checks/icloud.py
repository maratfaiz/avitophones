from __future__ import annotations

_LOCKED_KEYWORDS = [
    "в блоке",
    "icloud активирован",
    "требуется apple id",
    "заблокирован icloud",
    "найти айфон включен",
]
_CLEAN_KEYWORDS = [
    "icloud чист",
    "не в блоке",
    "icloud отвязан",
    "без icloud",
    "аккаунт отвязан",
    "icloud clean",
]


def guess_icloud_status(text: str | None) -> bool | None:
    """Heuristic Activation-Lock detection from free text (title/description
    or OCR'd screenshot text). There is no public Apple API for this, so
    keyword matching is the best-effort signal until a paid third-party
    checker is wired in. Returns True (locked), False (clean) or None
    (unknown) - never guesses.
    """
    if not text:
        return None

    lowered = text.lower()
    # Clean phrases are checked first: several (e.g. "не в блоке") contain a
    # locked phrase ("в блоке") as a substring, so the more specific,
    # negated match must win.
    if any(kw in lowered for kw in _CLEAN_KEYWORDS):
        return False
    if any(kw in lowered for kw in _LOCKED_KEYWORDS):
        return True
    return None
