from unittest.mock import ANY, Mock

from app.core.config import settings
from app.core.rate_limit import (
    get_redis_client,
    register_login_attempt,
    reset_login_attempts,
)


def test_register_login_attempt_returns_count():
    redis_client = Mock()
    redis_client.eval.return_value = 3

    result = register_login_attempt(redis_client, "127.0.0.1")

    assert result == 3
    redis_client.eval.assert_called_once_with(
        ANY,
        1,
        "login:failed:127.0.0.1",
        settings.login_window_seconds,
    )


def test_reset_login_attempts():
    redis_client = Mock()

    reset_login_attempts(redis_client, "127.0.0.1")

    redis_client.delete.assert_called_once_with("login:failed:127.0.0.1")


def test_get_redis_client(monkeypatch):
    expected_client = Mock()

    class FakeRedis:
        @staticmethod
        def from_url(url, decode_responses):
            assert url == settings.REDIS_URL
            assert decode_responses is True
            return expected_client

    get_redis_client.cache_clear()
    monkeypatch.setattr("app.core.rate_limit.Redis", FakeRedis)

    try:
        assert get_redis_client() is expected_client
    finally:
        get_redis_client.cache_clear()
