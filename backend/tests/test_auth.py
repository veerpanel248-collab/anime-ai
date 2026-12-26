from datetime import datetime, timedelta, timezone

import jwt

from app.config import get_settings


def test_register_login_and_me(client):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Akira Sato",
            "email": "Akira@Example.com",
            "password": "SafePassword99!",
        },
    )
    assert reg.status_code == 201
    data = reg.json()
    assert data["user"]["email"] == "akira@example.com"
    assert data["user"]["plan"] == "free"
    assert data["user"]["credits_balance"] == 100
    assert data["access_token"]

    dup = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Akira Copy",
            "email": "akira@example.com",
            "password": "SafePassword99!",
        },
    )
    assert dup.status_code == 409

    bad_login = client.post(
        "/api/v1/auth/login",
        json={"email": "akira@example.com", "password": "wrong"},
    )
    assert bad_login.status_code == 401

    login = client.post(
        "/api/v1/auth/login",
        json={"email": "akira@example.com", "password": "SafePassword99!"},
    )
    assert login.status_code == 200
    token = login.json()["access_token"]

    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["full_name"] == "Akira Sato"

    me_cookie = client.get("/api/v1/auth/me")
    assert me_cookie.status_code == 200

    out = client.post("/api/v1/auth/logout")
    assert out.status_code == 200
    assert client.get("/api/v1/auth/me").status_code == 401


def test_expired_and_invalid_tokens_rejected(client, registered_user):
    settings = get_settings()
    expired = jwt.encode(
        {
            "sub": registered_user["user"]["id"],
            "exp": datetime.now(timezone.utc) - timedelta(minutes=5),
        },
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )
    resp = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {expired}"})
    assert resp.status_code == 401
    assert "expired" in resp.json()["detail"].lower()

    bad = client.get("/api/v1/auth/me", headers={"Authorization": "Bearer not-a-jwt"})
    assert bad.status_code == 401
