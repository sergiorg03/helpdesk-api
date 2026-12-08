from app.core.security import create_access_token
from app.models import User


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


def get_auth_headers(user):
    token = create_access_token(subject=str(user.id))
    return {"Authorization": f"Bearer {token}"}


def test_admin_can_list_users(client, db_session):
    admin = create_test_user(db_session, "admin", "ADMIN")
    create_test_user(db_session, "customer", "CUSTOMER")
    create_test_user(db_session, "technician", "TECHNICIAN")

    response = client.get(
        "/users/",
        headers=get_auth_headers(admin),
    )

    assert response.status_code == 200
    assert len(response.json()) == 3
    assert response.json()[0]["username"] in {
        "admin",
        "customer",
        "technician",
    }


def test_customer_cannot_list_users(client, db_session):
    customer = create_test_user(db_session, "customer", "CUSTOMER")

    response = client.get(
        "/users/",
        headers=get_auth_headers(customer),
    )

    assert response.status_code == 403


def test_user_can_access_own_profile(client, db_session):
    customer = create_test_user(db_session, "customer", "CUSTOMER")

    response = client.get(
        f"/users/{customer.id}",
        headers=get_auth_headers(customer),
    )

    assert response.status_code == 200
    assert response.json()["id"] == str(customer.id)
    assert response.json()["username"] == "customer"
    assert response.json()["role"] == "CUSTOMER"


def test_customer_cannot_access_another_profile(client, db_session):
    customer = create_test_user(db_session, "customer", "CUSTOMER")
    another_customer = create_test_user(db_session, "another_customer", "CUSTOMER")

    response = client.get(
        f"/users/{another_customer.id}",
        headers=get_auth_headers(customer),
    )

    assert response.status_code == 403


def test_admin_can_access_another_user_profile(client, db_session):
    admin = create_test_user(db_session, "admin", "ADMIN")
    customer = create_test_user(db_session, "customer", "CUSTOMER")

    response = client.get(
        f"/users/{customer.id}",
        headers=get_auth_headers(admin),
    )

    assert response.status_code == 200
    assert response.json()["username"] == "customer"
    assert response.json()["role"] == "CUSTOMER"


def test_admin_can_update_user(client, db_session):
    admin = create_test_user(db_session, "admin", "ADMIN")
    customer = create_test_user(db_session, "customer", "CUSTOMER")

    response = client.patch(
        f"/users/{customer.id}",
        json={
            "username": "updated_customer",
            "email": "updated@example.com",
        },
        headers=get_auth_headers(admin),
    )

    assert response.status_code == 200
    assert response.json()["username"] == "updated_customer"
    assert response.json()["email"] == "updated@example.com"


def test_customer_can_update_own_profile(client, db_session):
    customer = create_test_user(db_session, "customer", "CUSTOMER")

    response = client.patch(
        f"/users/{customer.id}",
        json={"username": "new_customer"},
        headers=get_auth_headers(customer),
    )

    assert response.status_code == 200
    assert response.json()["username"] == "new_customer"


def test_customer_cannot_deactivate_own_account(client, db_session):
    customer = create_test_user(db_session, "customer", "CUSTOMER")

    response = client.patch(
        f"/users/{customer.id}",
        json={"is_active": False},
        headers=get_auth_headers(customer),
    )

    assert response.status_code == 403


def test_admin_can_change_user_role(client, db_session):
    admin = create_test_user(db_session, "admin", "ADMIN")
    customer = create_test_user(db_session, "customer", "CUSTOMER")

    response = client.patch(
        f"/users/{customer.id}/role",
        json={"role": "TECHNICIAN"},
        headers=get_auth_headers(admin),
    )

    assert response.status_code == 200
    assert response.json()["role"] == "TECHNICIAN"


def test_customer_cannot_change_user_role(client, db_session):
    customer = create_test_user(db_session, "customer", "CUSTOMER")
    another_customer = create_test_user(db_session, "another_customer", "CUSTOMER")

    response = client.patch(
        f"/users/{another_customer.id}/role",
        json={"role": "ADMIN"},
        headers=get_auth_headers(customer),
    )

    assert response.status_code == 403


def test_admin_cannot_change_own_role(client, db_session):
    admin = create_test_user(db_session, "admin", "ADMIN")

    response = client.patch(
        f"/users/{admin.id}/role",
        json={"role": "CUSTOMER"},
        headers=get_auth_headers(admin),
    )

    assert response.status_code == 400


def test_admin_can_promote_customer_to_admin(client, db_session):
    admin = create_test_user(db_session, "admin", "ADMIN")
    customer = create_test_user(db_session, "customer", "CUSTOMER")

    response = client.patch(
        f"/users/{customer.id}/role",
        json={"role": "ADMIN"},
        headers=get_auth_headers(admin),
    )

    assert response.status_code == 200
    assert response.json()["role"] == "ADMIN"


def test_admin_can_deactivate_another_user(client, db_session):
    admin = create_test_user(db_session, "admin", "ADMIN")
    customer = create_test_user(db_session, "customer", "CUSTOMER")

    response = client.patch(
        f"/users/{customer.id}",
        json={"is_active": False},
        headers=get_auth_headers(admin),
    )

    assert response.status_code == 200
    assert response.json()["is_active"] is False


def test_user_cannot_access_nonexistent_profile(client, db_session):
    from uuid import uuid4

    customer = create_test_user(db_session, "customer", "CUSTOMER")

    response = client.get(
        f"/users/{uuid4()}",
        headers=get_auth_headers(customer),
    )

    assert response.status_code == 404


def test_unauthenticated_user_cannot_list_users(client):
    response = client.get("/users/")

    assert response.status_code == 401


def test_user_can_get_own_history(client, db_session):
    customer = create_test_user(db_session, "customer", "CUSTOMER")

    response = client.patch(
        f"/users/{customer.id}",
        headers=get_auth_headers(customer),
        json={"username": "new_customer"},
    )
    assert response.status_code == 200

    response = client.get(
        f"/users/{customer.id}/history",
        headers=get_auth_headers(customer),
    )

    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["field_changed"] == "username"
    assert data[0]["old_value"] == "customer"
    assert data[0]["new_value"] == "new_customer"


def test_admin_can_get_another_user_history(client, db_session):
    admin = create_test_user(db_session, "admin", "ADMIN")
    customer = create_test_user(db_session, "customer", "CUSTOMER")

    client.patch(
        f"/users/{customer.id}",
        headers=get_auth_headers(admin),
        json={"is_active": False},
    )

    response = client.get(
        f"/users/{customer.id}/history",
        headers=get_auth_headers(admin),
    )

    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["field_changed"] == "is_active"


def test_customer_cannot_get_another_user_history(client, db_session):
    customer = create_test_user(db_session, "customer", "CUSTOMER")
    another = create_test_user(db_session, "another", "CUSTOMER")

    response = client.get(
        f"/users/{another.id}/history",
        headers=get_auth_headers(customer),
    )

    assert response.status_code == 403


def test_get_history_of_nonexistent_user_returns_404(client, db_session):
    admin = create_test_user(db_session, "admin", "ADMIN")

    from uuid import uuid4

    response = client.get(
        f"/users/{uuid4()}/history",
        headers=get_auth_headers(admin),
    )

    assert response.status_code == 404


def test_admin_can_create_user(client, db_session):
    admin = create_test_user(db_session, "admin", "ADMIN")

    response = client.post(
        "/users/",
        headers=get_auth_headers(admin),
        json={
            "username": "new_customer",
            "email": "new@example.com",
            "password": "SecurePassword123",
        },
    )

    assert response.status_code == 201
    data = response.json()
    assert data["username"] == "new_customer"
    assert data["role"] == "CUSTOMER"
    assert "hashed_password" not in data


def test_customer_cannot_create_user(client, db_session):
    customer = create_test_user(db_session, "customer", "CUSTOMER")

    response = client.post(
        "/users/",
        headers=get_auth_headers(customer),
        json={
            "username": "new_customer",
            "email": "new@example.com",
            "password": "SecurePassword123",
        },
    )

    assert response.status_code == 403


def test_create_user_rejects_duplicate_username(client, db_session):
    admin = create_test_user(db_session, "admin", "ADMIN")
    create_test_user(db_session, "existing", "CUSTOMER")

    response = client.post(
        "/users/",
        headers=get_auth_headers(admin),
        json={
            "username": "existing",
            "email": "different@example.com",
            "password": "SecurePassword123",
        },
    )

    assert response.status_code == 409


def test_create_user_requires_authentication(client):
    response = client.post(
        "/users/",
        json={
            "username": "new_customer",
            "email": "new@example.com",
            "password": "SecurePassword123",
        },
    )

    assert response.status_code == 401


def test_customer_cannot_update_another_user(client, db_session):
    customer = create_test_user(db_session, "customer", "CUSTOMER")
    another = create_test_user(db_session, "another", "CUSTOMER")

    response = client.patch(
        f"/users/{another.id}",
        json={"username": "hacked"},
        headers=get_auth_headers(customer),
    )

    assert response.status_code == 403


def test_technician_cannot_list_users(client, db_session):
    technician = create_test_user(db_session, "technician", "TECHNICIAN")

    response = client.get(
        "/users/",
        headers=get_auth_headers(technician),
    )

    assert response.status_code == 403


def test_inactive_user_cannot_access_protected_endpoint(client, db_session):
    customer = create_test_user(db_session, "customer", "CUSTOMER")

    headers = get_auth_headers(customer)

    customer.is_active = False
    db_session.commit()

    response = client.get("/users/", headers=headers)

    assert response.status_code == 401


def test_create_user_rejects_duplicate_email(client, db_session):
    admin = create_test_user(db_session, "admin", "ADMIN")
    create_test_user(db_session, "existing", "CUSTOMER")

    response = client.post(
        "/users/",
        headers=get_auth_headers(admin),
        json={
            "username": "new_customer",
            "email": "existing@example.com",
            "password": "SecurePassword123",
        },
    )

    assert response.status_code == 409


def test_unauthenticated_user_cannot_access_user_history(client, db_session):
    customer = create_test_user(db_session, "customer", "CUSTOMER")

    response = client.get(f"/users/{customer.id}/history")

    assert response.status_code == 401


def test_user_can_change_password_and_old_token_is_invalidated(
    client,
    db_session,
):
    from app.core.security import (
        create_access_token,
        hash_password,
        verify_password,
    )

    user = create_test_user(db_session, "password_user", "CUSTOMER")
    user.hashed_password = hash_password("OldPassword123")
    db_session.commit()

    old_headers = get_auth_headers(user)

    response = client.post(
        "/users/me/change-password",
        headers=old_headers,
        json={
            "current_password": "OldPassword123",
            "new_password": "NewPassword456",
        },
    )

    assert response.status_code == 204

    db_session.refresh(user)

    assert verify_password("NewPassword456", user.hashed_password)
    assert user.token_version == 1

    old_token_response = client.get(
        f"/users/{user.id}",
        headers=old_headers,
    )

    assert old_token_response.status_code == 401

    new_token = create_access_token(
        subject=str(user.id),
        token_version=user.token_version,
    )

    new_token_response = client.get(
        f"/users/{user.id}",
        headers={"Authorization": f"Bearer {new_token}"},
    )

    assert new_token_response.status_code == 200


def test_change_password_rejects_wrong_current_password(client, db_session):
    from app.core.security import hash_password

    user = create_test_user(db_session, "password_user", "CUSTOMER")
    user.hashed_password = hash_password("OldPassword123")
    db_session.commit()

    response = client.post(
        "/users/me/change-password",
        headers=get_auth_headers(user),
        json={
            "current_password": "WrongPassword123",
            "new_password": "NewPassword456",
        },
    )

    assert response.status_code == 400


def test_change_password_requires_authentication(client):
    response = client.post(
        "/users/me/change-password",
        json={
            "current_password": "OldPassword123",
            "new_password": "NewPassword456",
        },
    )

    assert response.status_code == 401


def test_change_password_rejects_same_password(client, db_session):
    from app.core.security import hash_password

    user = create_test_user(db_session, "password_user", "CUSTOMER")
    user.hashed_password = hash_password("OldPassword123")
    db_session.commit()

    response = client.post(
        "/users/me/change-password",
        headers=get_auth_headers(user),
        json={
            "current_password": "OldPassword123",
            "new_password": "OldPassword123",
        },
    )

    assert response.status_code == 422
