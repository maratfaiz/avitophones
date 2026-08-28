from __future__ import annotations

import httpx

from app.config import get_settings

settings = get_settings()


class ImeiOrgProvider:
    """Best-effort integration skeleton for a paid IMEI-check API such as
    imei.org/imei.info. Field names in the response are illustrative -
    adjust to the vendor's actual schema once real API docs/credentials are
    available; this keeps the same `check(imei) -> dict` contract as
    MockImeiProvider so the caller never needs to know which is active.
    """

    def __init__(self, base_url: str | None = None, api_key: str | None = None) -> None:
        self.base_url = base_url or settings.imei_org_base_url
        self.api_key = api_key or settings.imei_org_api_key

    def check(self, imei: str) -> dict:
        if not self.api_key:
            raise RuntimeError("IMEI_ORG_API_KEY is not configured")

        response = httpx.get(
            f"{self.base_url}/check",
            params={"imei": imei},
            headers={"Authorization": f"Bearer {self.api_key}"},
            timeout=20,
        )
        response.raise_for_status()
        data = response.json()

        return {
            "imei": imei,
            "model": data.get("model"),
            "region": data.get("region"),
            "activation_lock": bool(data.get("icloud_lock") or data.get("activation_lock")),
            "blacklisted": bool(data.get("blacklist_status")),
            "provider": "imei_org",
            "raw": data,
        }
