from app.services.rate_limiter import SlidingWindowLimiter


def test_allows_up_to_the_limit():
    limiter = SlidingWindowLimiter(window_seconds=60)
    for _ in range(5):
        assert limiter.allow("client-a", limit=5, now=0.0) is True
    assert limiter.allow("client-a", limit=5, now=0.0) is False


def test_different_keys_have_independent_budgets():
    limiter = SlidingWindowLimiter(window_seconds=60)
    for _ in range(5):
        limiter.allow("client-a", limit=5, now=0.0)
    assert limiter.allow("client-b", limit=5, now=0.0) is True


def test_old_hits_expire_out_of_the_window():
    limiter = SlidingWindowLimiter(window_seconds=60)
    for _ in range(5):
        limiter.allow("client-a", limit=5, now=0.0)
    assert limiter.allow("client-a", limit=5, now=0.0) is False
    # 61 seconds later the earlier hits have aged out of the 60s window
    assert limiter.allow("client-a", limit=5, now=61.0) is True
