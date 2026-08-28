from app.imei_providers.mock_provider import MockImeiProvider

provider = MockImeiProvider()


def test_mock_provider_is_deterministic_for_a_given_imei():
    first = provider.check("490154203237518")
    second = provider.check("490154203237518")
    assert first == second


def test_mock_provider_response_shape():
    result = provider.check("490154203237518")
    assert result["imei"] == "490154203237518"
    assert isinstance(result["activation_lock"], bool)
    assert isinstance(result["blacklisted"], bool)
    assert result["provider"] == "mock"


def test_mock_provider_differs_across_imeis():
    a = provider.check("490154203237518")
    b = provider.check("100000000000004")
    assert a["activation_lock"] != b["activation_lock"] or a["blacklisted"] != b["blacklisted"]
