from __future__ import annotations


class MockImeiProvider:
    """Deterministic mock IMEI-verification provider for dev/tests. Stands
    in for a paid service (imei.org/imei.info) until real credentials are
    configured (LISTING_PROVIDER-style config: IMEI_PROVIDER=imei_org).
    """

    def check(self, imei: str) -> dict:
        digit_sum = sum(int(d) for d in imei if d.isdigit())
        return {
            "imei": imei,
            "model": "Unknown (mock)",
            "region": "Global",
            "activation_lock": digit_sum % 5 == 0,
            "blacklisted": digit_sum % 11 == 0,
            "provider": "mock",
        }
