from __future__ import annotations

from app.config import get_settings
from app.imei_providers.base import ImeiProvider
from app.imei_providers.imei_org_provider import ImeiOrgProvider
from app.imei_providers.mock_provider import MockImeiProvider

settings = get_settings()


def get_imei_provider() -> ImeiProvider:
    if settings.imei_provider == "imei_org":
        return ImeiOrgProvider()
    return MockImeiProvider()
