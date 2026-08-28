import pytest

from app.collectors.apify_provider import ApifyProvider
from app.collectors.avito_official_provider import AvitoOfficialProvider
from app.collectors.mock_provider import MockProvider
from app.schemas import SearchRequest


def test_apify_provider_is_a_documented_placeholder():
    with pytest.raises(NotImplementedError):
        ApifyProvider().search(SearchRequest())


def test_avito_official_provider_is_a_documented_placeholder():
    with pytest.raises(NotImplementedError):
        AvitoOfficialProvider().search(SearchRequest())


def test_mock_provider_still_works_as_the_default():
    listings = MockProvider().search(SearchRequest(limit=3))
    assert len(listings) == 3
