from datetime import datetime, timedelta, timezone

import jwt
import pytest
from app.db.models.user_db import UserDb
from app.services.auth_service import ALGORITHM, SECRET_KEY

pytestmark = pytest.mark.integration

PASSWORD = "secret123"
TOO_LONG_PASSWORD = "ą" * 40  # 40 characters, 80 bytes


def _register(client, name="Julia", password=PASSWORD):
    return client.post(
        "/api/v1/auth/register", json={"name": name, "password": password}
    )


def _login(client, username="Julia", password=PASSWORD):
    return client.post(
        "/api/v1/auth/login", data={"username": username, "password": password}
    )


def _bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_register_login_and_use_protected_endpoint(auth_client):
    register = _register(auth_client)
    assert register.status_code == 201
    assert register.json()["name"] == "Julia"

    login = _login(auth_client)
    assert login.status_code == 200
    token = login.json()["access_token"]
    assert login.json()["token_type"] == "bearer"

    me = auth_client.get("/api/v1/auth/me", headers=_bearer(token))
    assert me.status_code == 200
    assert me.json() == register.json()

    products = auth_client.post(
        "/api/v1/user/products", json={}, headers=_bearer(token)
    )
    assert products.status_code == 200


def test_register_trims_name(auth_client):
    response = _register(auth_client, name="  Julia_1  ")

    assert response.status_code == 201
    assert response.json()["name"] == "Julia_1"


@pytest.mark.parametrize("name", ["Julia", "JULIA", "julia"])
def test_register_duplicate_name_ignoring_case_returns_conflict(auth_client, name):
    _register(auth_client, name="Julia")

    response = _register(auth_client, name=name)

    assert response.status_code == 409
    assert response.json()["detail"] == "Username already exists."


@pytest.mark.parametrize("name", ["ab", "1julia", "_julia", "Ju lia", "Julią"])
def test_register_rejects_invalid_name(auth_client, name):
    response = _register(auth_client, name=name)

    assert response.status_code == 422


def test_register_rejects_too_short_password(auth_client):
    response = _register(auth_client, password="12345")

    assert response.status_code == 422


def test_register_rejects_password_longer_than_72_bytes(auth_client):
    response = _register(auth_client, password=TOO_LONG_PASSWORD)

    assert response.status_code == 400
    assert response.json()["detail"] == "Password must be at most 72 bytes long."


def test_login_ignores_name_case(auth_client):
    _register(auth_client, name="Julia")

    response = _login(auth_client, username="jULIA")

    assert response.status_code == 200


@pytest.mark.parametrize(
    "username, password",
    [
        ("Julia", "wrong-password"),
        ("Nobody", PASSWORD),
        ("Julia", TOO_LONG_PASSWORD),
    ],
)
def test_login_with_invalid_credentials_returns_generic_unauthorized(
    auth_client, username, password
):
    _register(auth_client)

    response = _login(auth_client, username=username, password=password)

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid username or password."
    assert response.headers["WWW-Authenticate"] == "Bearer"


def test_protected_endpoint_without_token_returns_unauthorized(auth_client):
    response = auth_client.post("/api/v1/user/products", json={})

    assert response.status_code == 401


@pytest.mark.parametrize(
    "token",
    [
        "not-a-jwt",
        jwt.encode(
            {"sub": "1"}, "another-secret-key-of-sufficient-length", algorithm=ALGORITHM
        ),
        jwt.encode(
            {"sub": "1", "exp": datetime.now(timezone.utc) - timedelta(minutes=1)},
            SECRET_KEY,
            algorithm=ALGORITHM,
        ),
        jwt.encode({"sub": "not-an-id"}, SECRET_KEY, algorithm=ALGORITHM),
    ],
    ids=["malformed", "wrong-signature", "expired", "invalid-subject"],
)
def test_invalid_token_returns_unauthorized(auth_client, token):
    response = auth_client.get("/api/v1/auth/me", headers=_bearer(token))

    assert response.status_code == 401
    assert response.json()["detail"] == "Could not validate credentials."


def test_token_of_deleted_user_returns_unauthorized(auth_client, db_session):
    user_id = _register(auth_client).json()["id"]
    token = _login(auth_client).json()["access_token"]
    db_session.delete(db_session.get(UserDb, user_id))
    db_session.commit()

    response = auth_client.get("/api/v1/auth/me", headers=_bearer(token))

    assert response.status_code == 401
