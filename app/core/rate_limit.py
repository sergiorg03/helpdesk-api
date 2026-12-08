from functools import lru_cache

from redis import Redis

from app.core.config import settings


@lru_cache(maxsize=1)
def get_redis_client() -> Redis:
    """Return a shared Redis client for login rate limiting."""
    return Redis.from_url(
        settings.REDIS_URL,
        decode_responses=True,
    )


def register_login_attempt(
    redis_client: Redis,
    client_ip: str,
) -> int:
    """Atomically register a login attempt and return its count."""
    script = """
    local attempts = redis.call("INCR", KEYS[1])

    if attempts == 1 then
        redis.call("EXPIRE", KEYS[1], ARGV[1])
    end

    return attempts
    """

    return redis_client.eval(
        script,
        1,
        f"login:failed:{client_ip}",
        settings.login_window_seconds,
    )


def reset_login_attempts(
    redis_client: Redis,
    client_ip: str,
) -> None:
    """Reset login attempts after successful authentication."""
    redis_client.delete(f"login:failed:{client_ip}")


def register_password_reset_attempt(
    redis_client: Redis,
    client_ip: str,
) -> int:
    """Atomically register a password reset request."""
    script = """
    local attempts = redis.call("INCR", KEYS[1])

    if attempts == 1 then
        redis.call("EXPIRE", KEYS[1], ARGV[1])
    end

    return attempts
    """

    return redis_client.eval(
        script,
        1,
        f"password_reset:request:{client_ip}",
        settings.password_reset_window_seconds,
    )
