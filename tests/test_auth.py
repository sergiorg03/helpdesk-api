from datetime import UTC, datetime, timedelta
from unittest.mock import Mock

import jwt
import pytest
from redis.exceptions import RedisError

from app.core.config import settings
from app.core.security import create_access_token, decode_access_token, hash_password
from app.models import PasswordResetToken, User
from app.models.enums import UserRole
from app.services import password_reset as password_reset_service


def test_login_success(client, db_session):
    user = User(
        username="testadmin",
        email="testadmin@example.com",
        hashed_password=hash_password("TestPassword123!"),
        role="ADMIN",
    )

    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    response = client.post(
        "/auth/login",
        data={
            "username": "testadmin",
            "password": "TestPassword123!",
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["token_type"] == "bearer"
    assert "access_token" in data

    payload = decode_access_token(data["access_token"])

    assert payload["sub"] == str(user.id)


def test_login_invalid_password(client, db_session):
    user = User(
        username="testuser",
        email="testuser@example.com",
        hashed_password=hash_password("CorrectPassword123!"),
        role="CUSTOMER",
    )

    db_session.add(user)
    db_session.commit()

    response = client.post(
        "/auth/login",
        data={
            "username": "testuser",
            "password": "WrongPassword123!",
        },
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Incorrect username or password"


def test_get_current_user(client, db_session):
    user = User(
        username="currentuser",
        email="currentuser@example.com",
        hashed_password=hash_password("TestPassword123!"),
        role="CUSTOMER",
    )

    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    login_response = client.post(
        "/auth/login",
        data={
            "username": "currentuser",
            "password": "TestPassword123!",
        },
    )

    token = login_response.json()["access_token"]

    response = client.get(
        "/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.json()["id"] == str(user.id)
    assert response.json()["username"] == "currentuser"
    assert response.json()["role"] == "CUSTOMER"
    assert "hashed_password" not in response.json()


def test_get_current_user_without_token(client):
    response = client.get("/auth/me")

    assert response.status_code == 401
    assert response.json()["detail"] == "Not authenticated"


def test_admin_access(client, db_session):
    user = User(
        username="admin_test",
        email="admin_test@example.com",
        hashed_password=hash_password("AdminPassword123!"),
        role="ADMIN",
    )

    db_session.add(user)
    db_session.commit()

    login_response = client.post(
        "/auth/login",
        data={
            "username": "admin_test",
            "password": "AdminPassword123!",
        },
    )

    token = login_response.json()["access_token"]

    response = client.get(
        "/auth/admin-check",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.json()["message"] == "You have administrator permissions"


def test_technician_cannot_access_admin_route(client, db_session):
    user = User(
        username="technician_test",
        email="technician_test@example.com",
        hashed_password=hash_password("TechnicianPassword123!"),
        role="TECHNICIAN",
    )

    db_session.add(user)
    db_session.commit()

    login_response = client.post(
        "/auth/login",
        data={
            "username": "technician_test",
            "password": "TechnicianPassword123!",
        },
    )

    token = login_response.json()["access_token"]

    response = client.get(
        "/auth/admin-check",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 403
    assert response.json()["detail"] == (
        "You do not have permission to perform this action"
    )


def test_inactive_user_cannot_login(client, db_session):
    user = User(
        username="inactive_user",
        email="inactive@example.com",
        hashed_password=hash_password("InactivePassword123!"),
        role="CUSTOMER",
        is_active=False,
    )

    db_session.add(user)
    db_session.commit()

    response = client.post(
        "/auth/login",
        data={
            "username": "inactive_user",
            "password": "InactivePassword123!",
        },
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "Inactive user"


def test_login_unknown_user(client):
    response = client.post(
        "/auth/login",
        data={
            "username": "nonexistent",
            "password": "SomePassword123!",
        },
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Incorrect username or password"


def test_get_current_user_with_invalid_token(client):
    response = client.get(
        "/auth/me",
        headers={"Authorization": "Bearer invalid.token.value"},
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Could not validate credentials"


def test_get_current_user_with_expired_token(client):
    token = create_access_token(
        subject="00000000-0000-0000-0000-000000000001",
        expires_delta=timedelta(seconds=-1),
    )

    response = client.get(
        "/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 401


def test_inactive_user_cannot_use_existing_token(client, db_session):
    user = User(
        username="deactivated_user",
        email="deactivated@example.com",
        hashed_password=hash_password("TestPassword123!"),
        role="CUSTOMER",
    )

    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    login_response = client.post(
        "/auth/login",
        data={
            "username": "deactivated_user",
            "password": "TestPassword123!",
        },
    )

    token = login_response.json()["access_token"]

    user.is_active = False
    db_session.commit()

    response = client.get(
        "/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Inactive user"


def test_get_current_user_with_invalid_user_id(client):
    token = create_access_token(subject="not-a-valid-uuid")

    response = client.get(
        "/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Could not validate credentials"


def test_get_current_user_with_nonexistent_user(client):
    token = create_access_token(
        subject="00000000-0000-0000-0000-000000000001",
    )

    response = client.get(
        "/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Could not validate credentials"


def test_decode_token_without_subject():
    token = jwt.encode(
        {"exp": datetime.now(UTC) + timedelta(minutes=5)},
        settings.secret_key,
        algorithm=settings.algorithm,
    )

    with pytest.raises(jwt.MissingRequiredClaimError):
        decode_access_token(token)


def test_decode_token_without_expiration():
    token = jwt.encode(
        {"sub": "00000000-0000-0000-0000-000000000001"},
        settings.secret_key,
        algorithm=settings.algorithm,
    )

    with pytest.raises(jwt.MissingRequiredClaimError):
        decode_access_token(token)


def test_decode_token_with_invalid_signature():
    token = jwt.encode(
        {
            "sub": "00000000-0000-0000-0000-000000000001",
            "exp": datetime.now(UTC) + timedelta(minutes=5),
        },
        "this-is-a-different-secret-key-for-testing",
        algorithm=settings.algorithm,
    )

    with pytest.raises(jwt.InvalidTokenError):
        decode_access_token(token)


'''def test_get_current_user_with_non_string_subject(client):
    token = jwt.encode(
        {
            "sub": 12345,
            "exp": datetime.now(UTC) + timedelta(minutes=5),
        },
        settings.secret_key,
        algorithm=settings.algorithm,
    )

    response = client.get(
        "/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Could not validate credentials"'''


def test_login_rate_limit_returns_429(client, mock_redis_client):
    mock_redis_client.eval.return_value = 6

    response = client.post(
        "/auth/login",
        data={
            "username": "testuser",
            "password": "WrongPassword123!",
        },
    )

    assert response.status_code == 429
    mock_redis_client.eval.assert_called_once()


def test_failed_login_registers_attempt(client, mock_redis_client):
    response = client.post(
        "/auth/login",
        data={
            "username": "unknown_user",
            "password": "WrongPassword123!",
        },
    )

    assert response.status_code == 401
    mock_redis_client.eval.assert_called_once()


def test_successful_login_resets_attempts(
    client,
    db_session,
    mock_redis_client,
):
    user = User(
        username="rate_limit_test",
        email="rate_limit@example.com",
        hashed_password=hash_password("TestPassword123!"),
        role="CUSTOMER",
    )

    db_session.add(user)
    db_session.commit()

    response = client.post(
        "/auth/login",
        data={
            "username": "rate_limit_test",
            "password": "TestPassword123!",
        },
    )

    assert response.status_code == 200
    mock_redis_client.delete.assert_called_once_with("login:failed:testclient")


def test_login_returns_503_when_redis_is_unavailable(
    client,
    mock_redis_client,
):
    mock_redis_client.eval.side_effect = RedisError("Redis unavailable")

    response = client.post(
        "/auth/login",
        data={
            "username": "testuser",
            "password": "WrongPassword123!",
        },
    )

    assert response.status_code == 503
    assert response.json()["detail"] == (
        "Authentication service temporarily unavailable"
    )


def test_login_returns_503_when_registering_attempt_fails(
    client,
    mock_redis_client,
):
    mock_redis_client.eval.side_effect = RedisError("Redis unavailable")

    response = client.post(
        "/auth/login",
        data={
            "username": "unknown_user",
            "password": "WrongPassword123!",
        },
    )

    assert response.status_code == 503


def test_login_returns_503_when_resetting_attempts_fails(
    client,
    db_session,
    mock_redis_client,
):
    user = User(
        username="redis_reset_test",
        email="redis_reset@example.com",
        hashed_password=hash_password("TestPassword123!"),
        role="CUSTOMER",
    )

    db_session.add(user)
    db_session.commit()

    mock_redis_client.delete.side_effect = RedisError("Redis unavailable")

    response = client.post(
        "/auth/login",
        data={
            "username": "redis_reset_test",
            "password": "TestPassword123!",
        },
    )

    assert response.status_code == 503
    assert response.json()["detail"] == (
        "Authentication service temporarily unavailable"
    )


def test_get_current_user_with_non_string_subject(
    client,
    monkeypatch,
):
    monkeypatch.setattr(
        "app.api.dependencies.decode_access_token",
        lambda token: {"sub": 12345},
    )

    response = client.get(
        "/auth/me",
        headers={"Authorization": "Bearer valid.test.token"},
    )

    assert response.status_code == 401
    assert response.json()["detail"] == ("Could not validate credentials")


def test_login_nonexistent_user_verifies_dummy_password(client, monkeypatch):
    from app.core.security import DUMMY_PASSWORD_HASH

    calls = []

    def mock_verify_password(plain_password, hashed_password):
        calls.append((plain_password, hashed_password))
        return False

    monkeypatch.setattr(
        "app.api.routes.auth.verify_password",
        mock_verify_password,
    )

    response = client.post(
        "/auth/login",
        data={
            "username": "nonexistent",
            "password": "WrongPassword123!",
        },
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Incorrect username or password"
    assert len(calls) == 1
    assert calls[0][1] == DUMMY_PASSWORD_HASH


def test_login_wrong_password_returns_same_response(client, db_session):
    user = User(
        username="testuser",
        email="test@example.com",
        hashed_password=hash_password("CorrectPassword123!"),
        role=UserRole.CUSTOMER,
    )
    db_session.add(user)
    db_session.commit()

    response = client.post(
        "/auth/login",
        data={
            "username": "testuser",
            "password": "WrongPassword123!",
        },
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Incorrect username or password"


def test_password_reset_request_existing_user(
    client,
    db_session,
    monkeypatch,
):
    user = User(
        username="reset_user",
        email="reset@example.com",
        hashed_password=hash_password("OldPassword123!"),
        role=UserRole.CUSTOMER,
    )
    db_session.add(user)
    db_session.commit()

    monkeypatch.setattr(
        settings,
        "password_reset_base_url",
        "https://example.com/reset",
    )

    delay_mock = Mock()
    monkeypatch.setattr(
        "app.api.routes.auth.send_password_reset_email_task.delay",
        delay_mock,
    )

    response = client.post(
        "/auth/password-reset/request",
        json={"email": "reset@example.com"},
    )

    assert response.status_code == 202
    assert response.json()["message"] == (
        "If the account exists, password reset instructions will be sent."
    )

    delay_mock.assert_called_once_with(to_email="reset@example.com")

    assert db_session.query(PasswordResetToken).filter_by(user_id=user.id).count() == 0


def test_password_reset_request_unknown_email(
    client,
    monkeypatch,
):
    monkeypatch.setattr(
        settings,
        "password_reset_base_url",
        "https://example.com/reset",
    )

    delay_mock = Mock()
    monkeypatch.setattr(
        "app.api.routes.auth.send_password_reset_email_task.delay",
        delay_mock,
    )

    response = client.post(
        "/auth/password-reset/request",
        json={"email": "unknown@example.com"},
    )

    assert response.status_code == 202
    assert response.json()["message"] == (
        "If the account exists, password reset instructions will be sent."
    )

    delay_mock.assert_called_once_with(to_email="unknown@example.com")


def test_password_reset_request_inactive_user(
    client,
    db_session,
    monkeypatch,
):
    monkeypatch.setattr(
        settings,
        "password_reset_base_url",
        "https://example.com/reset",
    )

    user = User(
        username="inactive_reset",
        email="inactive-reset@example.com",
        hashed_password=hash_password("OldPassword123!"),
        role=UserRole.CUSTOMER,
        is_active=False,
    )
    db_session.add(user)
    db_session.commit()

    delay_mock = Mock()
    monkeypatch.setattr(
        "app.api.routes.auth.send_password_reset_email_task.delay",
        delay_mock,
    )

    response = client.post(
        "/auth/password-reset/request",
        json={"email": user.email},
    )

    assert response.status_code == 202
    assert response.json()["message"] == (
        "If the account exists, password reset instructions will be sent."
    )

    delay_mock.assert_called_once_with(to_email=user.email)

    assert (
        db_session.query(PasswordResetToken).filter_by(user_id=user.id).first() is None
    )


def test_password_reset_request_rate_limit(
    client,
    mock_redis_client,
    monkeypatch,
):
    monkeypatch.setattr(
        settings,
        "password_reset_base_url",
        "https://example.com/reset",
    )
    mock_redis_client.eval.return_value = settings.password_reset_max_attempts + 1

    response = client.post(
        "/auth/password-reset/request",
        json={"email": "reset@example.com"},
    )

    assert response.status_code == 429
    mock_redis_client.eval.assert_called_once()


def test_password_reset_request_redis_unavailable(
    client,
    mock_redis_client,
):
    mock_redis_client.eval.side_effect = RedisError("Redis unavailable")

    response = client.post(
        "/auth/password-reset/request",
        json={"email": "reset@example.com"},
    )

    assert response.status_code == 503


def test_password_reset_confirm_invalid_token(client):
    response = client.post(
        "/auth/password-reset/confirm",
        json={
            "token": "invalid-token",
            "new_password": "NewPassword123!",
        },
    )

    assert response.status_code == 400
    assert response.json()["detail"] == ("Invalid or expired password reset token")


def test_password_reset_confirm_success(
    client,
    db_session,
):
    user = User(
        username="confirm_reset",
        email="confirm-reset@example.com",
        hashed_password=hash_password("OldPassword123!"),
        role=UserRole.CUSTOMER,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    old_token_version = user.token_version

    raw_token = password_reset_service.create_password_reset_token(
        db=db_session,
        user=user,
    )

    response = client.post(
        "/auth/password-reset/confirm",
        json={
            "token": raw_token,
            "new_password": "NewPassword123!",
        },
    )

    assert response.status_code == 204

    db_session.refresh(user)

    assert user.token_version == old_token_version + 1
    assert user.hashed_password != hash_password("OldPassword123!")
    assert (
        password_reset_service.reset_password(
            db_session,
            raw_token,
            "AnotherPassword123!",
        )
        is False
    )


def test_password_reset_request_celery_unavailable(
    client,
    monkeypatch,
):
    monkeypatch.setattr(
        settings,
        "password_reset_base_url",
        "https://example.com/reset",
    )

    def failing_delay(**kwargs):
        raise RuntimeError("Celery unavailable")

    monkeypatch.setattr(
        "app.api.routes.auth.send_password_reset_email_task.delay",
        failing_delay,
    )

    with pytest.raises(RuntimeError, match="Celery unavailable"):
        client.post(
            "/auth/password-reset/request",
            json={"email": "user@example.com"},
        )


def test_password_reset_request_handles_redis_error(
    client,
    monkeypatch,
):
    monkeypatch.setattr(
        settings,
        "password_reset_base_url",
        "https://example.com/reset",
    )

    def failing_register(*args, **kwargs):
        raise RedisError("Redis unavailable")

    monkeypatch.setattr(
        "app.api.routes.auth.register_password_reset_attempt",
        failing_register,
    )

    response = client.post(
        "/auth/password-reset/request",
        json={"email": "user@example.com"},
    )

    assert response.status_code == 503
    assert response.json()["detail"] == (
        "Authentication service temporarily unavailable"
    )
