from __future__ import annotations

from typing import Protocol


class ImeiProvider(Protocol):
    """Strategy interface for the paid (tier-2) IMEI lookup step - so a
    provider can be swapped (imei.org, imei.info, ...) via config without
    touching the calling task."""

    def check(self, imei: str) -> dict: ...
