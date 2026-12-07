import pytest
from pydantic import ValidationError

from app.core.config import Settings


def test_settings_reject_unsupported_jwt_algorithm():
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            database_url="sqlite:///./test.db",
            secret_key="test-secret-key-with-at-least-32-characters",
            algorithm="HS512",
        )
