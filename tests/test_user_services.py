from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from fastapi import HTTPException
from sqlalchemy import select

from app.core.security import verify_password
from app.models import PasswordResetToken, User, UserHistory
from app.models.enums import UserRole
from app.repositories import user as user_repository
from app.schemas import UserCreate, UserRoleUpdate, UserUpdate
from app.services import user as user_service
from app.services.password_reset import create_password_reset_token, reset_password
from app.services.user import create_user


def create_test_user(db_session, username, role, is_active=True):
    user = User(
        username=username,
        email=f"{username}@example.com",
        hashed_password="fake_hash",
        role=role,
        is_active=is_active,
    )

    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    return user


def test_admin_can_list_users(db_session):
    admin = create_test_user(db_session, "admin", "ADMIN")
    create_test_user(db_session, "customer", "CUSTOMER")

    users = user_service.get_users(db_session, admin)

    assert len(users) == 2


def test_customer_cannot_list_users(db_session):
    customer = create_test_user(db_session, "customer", "CUSTOMER")

    with pytest.raises(HTTPException) as exc:
        user_service.get_users(db_session, customer)

    assert exc.value.status_code == 403


def test_user_can_access_own_profile(db_session):
    customer = create_test_user(db_session, "customer", "CUSTOMER")

    result = user_service.get_user(db_session, customer.id, customer)

    assert result.id == customer.id


def test_customer_cannot_access_another_profile(db_session):
    customer = create_test_user(db_session, "customer", "CUSTOMER")
    another_user = create_test_user(db_session, "another", "CUSTOMER")

    with pytest.raises(HTTPException) as exc:
        user_service.get_user(db_session, another_user.id, customer)

    assert exc.value.status_code == 403


def test_admin_can_update_user(db_session):
    admin = create_test_user(db_session, "admin", "ADMIN")
    customer = create_test_user(db_session, "customer", "CUSTOMER")

    updated = user_service.update_user(
        db_session,
        customer.id,
        UserUpdate(username="new_customer"),
        admin,
    )

    assert updated.username == "new_customer"


def test_customer_can_update_own_profile(db_session):
    customer = create_test_user(db_session, "customer", "CUSTOMER")

    updated = user_service.update_user(
        db_session,
        customer.id,
        UserUpdate(username="new_customer"),
        customer,
    )

    assert updated.username == "new_customer"


def test_customer_cannot_deactivate_account(db_session):
    customer = create_test_user(db_session, "customer", "CUSTOMER")

    with pytest.raises(HTTPException) as exc:
        user_service.update_user(
            db_session,
            customer.id,
            UserUpdate(is_active=False),
            customer,
        )

    assert exc.value.status_code == 403


def test_admin_can_change_user_role(db_session):
    admin = create_test_user(db_session, "admin", "ADMIN")
    customer = create_test_user(db_session, "customer", "CUSTOMER")

    updated = user_service.update_user_role(
        db_session,
        customer.id,
        UserRoleUpdate(role=UserRole.TECHNICIAN),
        admin,
    )

    assert updated.role == UserRole.TECHNICIAN


def test_admin_can_promote_another_user_to_admin(db_session):
    admin = create_test_user(db_session, "admin", "ADMIN")
    customer = create_test_user(db_session, "customer", "CUSTOMER")

    updated = user_service.update_user_role(
        db_session,
        customer.id,
        UserRoleUpdate(role=UserRole.ADMIN),
        admin,
    )

    assert updated.role == UserRole.ADMIN


def test_admin_cannot_change_own_role(db_session):
    admin = create_test_user(db_session, "admin", "ADMIN")

    with pytest.raises(HTTPException) as exc:
        user_service.update_user_role(
            db_session,
            admin.id,
            UserRoleUpdate(role=UserRole.CUSTOMER),
            admin,
        )

    assert exc.value.status_code == 400


def test_admin_cannot_deactivate_own_account(db_session):
    admin = create_test_user(db_session, "admin", "ADMIN")

    with pytest.raises(HTTPException) as exc:
        user_service.update_user(
            db_session,
            admin.id,
            UserUpdate(is_active=False),
            admin,
        )

    assert exc.value.status_code == 400


def test_admin_can_deactivate_another_admin_when_multiple_exist(db_session):
    admin = create_test_user(db_session, "admin", "ADMIN")
    another_admin = create_test_user(db_session, "another_admin", "ADMIN")

    updated = user_service.update_user(
        db_session,
        another_admin.id,
        UserUpdate(is_active=False),
        admin,
    )

    assert updated.is_active is False
    assert user_repository.count_active_admins(db_session) == 1


def test_admin_can_demote_another_admin_when_multiple_exist(db_session):
    admin = create_test_user(db_session, "admin", "ADMIN")
    another_admin = create_test_user(db_session, "another_admin", "ADMIN")

    updated = user_service.update_user_role(
        db_session,
        another_admin.id,
        UserRoleUpdate(role=UserRole.TECHNICIAN),
        admin,
    )

    assert updated.role == UserRole.TECHNICIAN


def test_admin_can_create_customer(db_session):
    admin = create_test_user(db_session, "admin", "ADMIN")

    user_data = UserCreate(
        username="new_customer",
        email="new@example.com",
        password="SecurePassword123",
    )

    user = create_user(db_session, user_data, admin)

    assert user.username == "new_customer"
    assert user.email == "new@example.com"
    assert user.role == UserRole.CUSTOMER
    assert user.is_active is True
    assert user.hashed_password != "SecurePassword123"
    assert verify_password("SecurePassword123", user.hashed_password)


def test_admin_can_create_user_with_custom_role(db_session):
    admin = create_test_user(db_session, "admin", "ADMIN")

    user_data = UserCreate(
        username="new_technician",
        email="technician@example.com",
        password="SecurePassword123",
        role=UserRole.TECHNICIAN,
    )

    user = create_user(db_session, user_data, admin)

    assert user.role == UserRole.TECHNICIAN


def test_customer_cannot_create_users(db_session):
    customer = create_test_user(db_session, "customer", "CUSTOMER")

    user_data = UserCreate(
        username="new_user",
        email="new@example.com",
        password="SecurePassword123",
    )

    with pytest.raises(HTTPException) as exc:
        create_user(db_session, user_data, customer)

    assert exc.value.status_code == 403


def test_create_user_rejects_duplicate_username(db_session):
    admin = create_test_user(db_session, "admin", "ADMIN")
    create_test_user(db_session, "existing", "CUSTOMER")

    user_data = UserCreate(
        username="existing",
        email="different@example.com",
        password="SecurePassword123",
    )

    with pytest.raises(HTTPException) as exc:
        create_user(db_session, user_data, admin)

    assert exc.value.status_code == 409


def test_create_user_rejects_duplicate_email(db_session):
    admin = create_test_user(db_session, "admin", "ADMIN")
    create_test_user(db_session, "existing", "CUSTOMER")

    user_data = UserCreate(
        username="new_user",
        email="existing@example.com",
        password="SecurePassword123",
    )

    with pytest.raises(HTTPException) as exc:
        create_user(db_session, user_data, admin)

    assert exc.value.status_code == 409


def test_admin_cannot_deactivate_last_active_admin(db_session):
    admin = create_test_user(db_session, "admin", UserRole.ADMIN)
    another_admin = create_test_user(db_session, "another_admin", UserRole.ADMIN)

    user_service.update_user(
        db_session,
        another_admin.id,
        UserUpdate(is_active=False),
        admin,
    )

    with pytest.raises(HTTPException) as exc:
        user_service.update_user(
            db_session,
            admin.id,
            UserUpdate(is_active=False),
            another_admin,
        )

    assert exc.value.status_code == 400


def test_admin_cannot_demote_last_active_admin(db_session):
    inactive_admin = create_test_user(
        db_session, "inactive_admin", UserRole.ADMIN, is_active=False
    )
    active_admin = create_test_user(db_session, "active_admin", UserRole.ADMIN)

    with pytest.raises(HTTPException) as exc:
        user_service.update_user_role(
            db_session,
            active_admin.id,
            UserRoleUpdate(role=UserRole.TECHNICIAN),
            inactive_admin,
        )

    assert exc.value.status_code == 400


def test_user_update_is_recorded_in_history(db_session):
    admin = create_test_user(db_session, "admin", UserRole.ADMIN)
    customer = create_test_user(db_session, "customer", UserRole.CUSTOMER)

    user_service.update_user(
        db_session,
        customer.id,
        UserUpdate(username="new_customer"),
        admin,
    )

    history = user_service.get_user_history(
        db_session,
        customer.id,
        admin,
    )

    assert len(history) == 1
    assert history[0].field_changed == "username"
    assert history[0].old_value == "customer"
    assert history[0].new_value == "new_customer"
    assert history[0].changed_by_id == admin.id


def test_customer_cannot_access_another_users_history(db_session):
    customer = create_test_user(db_session, "customer", UserRole.CUSTOMER)
    another_customer = create_test_user(db_session, "another", UserRole.CUSTOMER)

    with pytest.raises(HTTPException) as exc:
        user_service.get_user_history(
            db_session,
            another_customer.id,
            customer,
        )

    assert exc.value.status_code == 403


def test_update_user_rejects_duplicate_username(db_session):
    admin = create_test_user(db_session, "admin", UserRole.ADMIN)
    customer = create_test_user(db_session, "customer", UserRole.CUSTOMER)
    create_test_user(db_session, "existing", UserRole.CUSTOMER)

    with pytest.raises(HTTPException) as exc:
        user_service.update_user(
            db_session,
            customer.id,
            UserUpdate(username="existing"),
            admin,
        )

    assert exc.value.status_code == 409
    assert exc.value.detail == "Username already exists"


def test_update_user_rejects_duplicate_email(db_session):
    admin = create_test_user(db_session, "admin", UserRole.ADMIN)
    customer = create_test_user(db_session, "customer", UserRole.CUSTOMER)
    existing = create_test_user(db_session, "existing", UserRole.CUSTOMER)

    with pytest.raises(HTTPException) as exc:
        user_service.update_user(
            db_session,
            customer.id,
            UserUpdate(email=existing.email),
            admin,
        )

    assert exc.value.status_code == 409
    assert exc.value.detail == "Email already exists"


def test_admin_cannot_change_role_of_nonexistent_user(db_session):
    admin = create_test_user(db_session, "admin", UserRole.ADMIN)

    with pytest.raises(HTTPException) as exc:
        user_service.update_user_role(
            db_session,
            uuid4(),
            UserRoleUpdate(role=UserRole.TECHNICIAN),
            admin,
        )

    assert exc.value.status_code == 404
    assert exc.value.detail == "User not found"


def test_get_nonexistent_user_returns_404(db_session):
    admin = create_test_user(db_session, "admin", UserRole.ADMIN)

    with pytest.raises(HTTPException) as exc:
        user_service.get_user(db_session, uuid4(), admin)

    assert exc.value.status_code == 404
    assert exc.value.detail == "User not found"


def test_customer_cannot_change_user_role(db_session):
    customer = create_test_user(db_session, "customer", UserRole.CUSTOMER)
    another_customer = create_test_user(
        db_session, "another_customer", UserRole.CUSTOMER
    )

    with pytest.raises(HTTPException) as exc:
        user_service.update_user_role(
            db_session,
            another_customer.id,
            UserRoleUpdate(role=UserRole.TECHNICIAN),
            customer,
        )

    assert exc.value.status_code == 403
    assert exc.value.detail == "Only administrators can change user roles"


def test_updating_user_with_same_value_does_not_record_history(db_session):
    customer = create_test_user(db_session, "customer", UserRole.CUSTOMER)

    updated = user_service.update_user(
        db_session,
        customer.id,
        UserUpdate(username="customer"),
        customer,
    )

    history = db_session.scalars(
        select(UserHistory).where(UserHistory.user_id == customer.id)
    ).all()

    assert updated.username == "customer"
    assert history == []


def test_change_password_success(db_session):
    from app.core.security import hash_password, verify_password
    from app.services.user import change_password

    user = create_test_user(db_session, "password_user", "CUSTOMER")
    user.hashed_password = hash_password("OldPassword123")
    db_session.commit()

    change_password(
        db=db_session,
        current_user=user,
        current_password="OldPassword123",
        new_password="NewPassword456",
    )

    db_session.refresh(user)

    assert verify_password("NewPassword456", user.hashed_password)
    assert not verify_password("OldPassword123", user.hashed_password)
    assert user.token_version == 1


def test_change_password_rejects_wrong_current_password(db_session):
    import pytest
    from fastapi import HTTPException

    from app.core.security import hash_password
    from app.services.user import change_password

    user = create_test_user(db_session, "password_user", "CUSTOMER")
    user.hashed_password = hash_password("OldPassword123")
    db_session.commit()

    original_hash = user.hashed_password

    with pytest.raises(HTTPException) as exc_info:
        change_password(
            db=db_session,
            current_user=user,
            current_password="WrongPassword123",
            new_password="NewPassword456",
        )

    assert exc_info.value.status_code == 400
    assert user.hashed_password == original_hash
    assert user.token_version == 0


def test_create_password_reset_token(db_session):
    user = User(
        username="reset_service",
        email="reset-service@example.com",
        hashed_password="old_hash",
        role=UserRole.CUSTOMER,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    raw_token = create_password_reset_token(db_session, user)

    assert raw_token
    assert len(raw_token) > 20

    stored_token = db_session.query(PasswordResetToken).filter_by(user_id=user.id).one()

    assert stored_token.token_hash != raw_token
    assert stored_token.used_at is None
    assert stored_token.expires_at.replace(tzinfo=UTC) > datetime.now(UTC)


def test_create_password_reset_token_replaces_previous_token(
    db_session,
):
    user = User(
        username="reset_replace",
        email="reset-replace@example.com",
        hashed_password="old_hash",
        role=UserRole.CUSTOMER,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    first_token = create_password_reset_token(db_session, user)
    second_token = create_password_reset_token(db_session, user)

    assert first_token != second_token

    stored_tokens = (
        db_session.query(PasswordResetToken).filter_by(user_id=user.id).all()
    )

    assert len(stored_tokens) == 1
    assert reset_password(db_session, first_token, "NewPassword123!") is False


def test_reset_password_invalid_token(db_session):
    assert (
        reset_password(
            db_session,
            "invalid-token",
            "NewPassword123!",
        )
        is False
    )


def test_reset_password_expired_token(db_session):
    import hashlib
    import secrets

    user = User(
        username="expired_reset",
        email="expired-reset@example.com",
        hashed_password="old_hash",
        role=UserRole.CUSTOMER,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    raw_token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(raw_token.encode()).hexdigest()

    expired_token = PasswordResetToken(
        user_id=user.id,
        token_hash=token_hash,
        expires_at=datetime.now(UTC) - timedelta(minutes=1),
    )
    db_session.add(expired_token)
    db_session.commit()

    assert (
        reset_password(
            db_session,
            raw_token,
            "NewPassword123!",
        )
        is False
    )


def test_reset_password_inactive_user(db_session):

    user = User(
        username="inactive_reset_service",
        email="inactive-reset-service@example.com",
        hashed_password="old_hash",
        role=UserRole.CUSTOMER,
        is_active=False,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    raw_token = create_password_reset_token(db_session, user)

    assert (
        reset_password(
            db_session,
            raw_token,
            "NewPassword123!",
        )
        is False
    )


def test_reset_password_success(db_session):
    user = User(
        username="successful_reset",
        email="successful-reset@example.com",
        hashed_password="old_hash",
        role=UserRole.CUSTOMER,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    raw_token = create_password_reset_token(db_session, user)

    result = reset_password(
        db_session,
        raw_token,
        "NewPassword123!",
    )

    assert result is True

    db_session.refresh(user)

    assert user.token_version == 1
    assert user.hashed_password != "old_hash"

    stored_token = db_session.query(PasswordResetToken).filter_by(user_id=user.id).one()
    assert stored_token.used_at is not None


def test_reset_password_user_missing(db_session):
    import hashlib
    import secrets
    import uuid

    raw_token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(raw_token.encode()).hexdigest()

    reset_token = PasswordResetToken(
        user_id=uuid.uuid4(),
        token_hash=token_hash,
        expires_at=datetime.now(UTC) + timedelta(minutes=15),
    )
    db_session.add(reset_token)
    db_session.commit()

    assert (
        reset_password(
            db_session,
            raw_token,
            "NewPassword123!",
        )
        is False
    )
