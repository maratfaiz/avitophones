from __future__ import annotations

import re

IMEI_RE = re.compile(r"\b\d{15}\b")


def extract_imei(text: str | None) -> str | None:
    """Finds a 15-digit IMEI-shaped number in free text (description, or
    OCR output from a Settings/IMEI screenshot)."""
    if not text:
        return None
    match = IMEI_RE.search(text)
    return match.group(0) if match else None


def verify_imei(imei: str | None) -> bool | None:
    """Stub for an external IMEI-verification API integration (e.g.
    imei.org / imei.info). Returns None ("not checked") when no IMEI was
    found, rather than guessing; otherwise validates the basic 15-digit
    format as a placeholder for a real Luhn/registry check.
    """
    if not imei:
        return None
    return len(imei) == 15 and imei.isdigit()
