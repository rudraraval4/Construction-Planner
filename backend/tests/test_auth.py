"""Auth API: registration, login, cookie session, refresh rotation, logout, CSRF."""

from fastapi.testclient import TestClient

REGISTER = {"email": "alice@test.com", "password": "password123", "name": "Alice"}


def test_register_sets_auth_cookies(client: TestClient):
    resp = client.post("/auth/register", json=REGISTER)
    assert resp.status_code == 201
    assert resp.json()["email"] == "alice@test.com"
    cookies = resp.cookies
    assert "access_token" in cookies
    assert "refresh_token" in cookies
    assert "csrf_token" in cookies


def test_duplicate_email_conflicts(client: TestClient):
    client.post("/auth/register", json=REGISTER)
    resp = client.post("/auth/register", json=REGISTER)
    assert resp.status_code == 409
    assert resp.json()["code"] == "conflict"


def test_login_wrong_password_rejected(client: TestClient):
    client.post("/auth/register", json=REGISTER)
    client.cookies.clear()
    resp = client.post("/auth/login", json={"email": REGISTER["email"], "password": "nope"})
    assert resp.status_code == 401


def test_me_requires_auth(client: TestClient):
    assert client.get("/auth/me").status_code == 401


def test_me_returns_current_user_via_cookie(client: TestClient):
    client.post("/auth/register", json=REGISTER)
    resp = client.get("/auth/me")  # cookies persist on the client
    assert resp.status_code == 200
    assert resp.json()["email"] == REGISTER["email"]


def test_refresh_rotates_and_old_token_is_revoked(client: TestClient):
    client.post("/auth/register", json=REGISTER)
    old_refresh = client.cookies.get("refresh_token")
    csrf = client.cookies.get("csrf_token")

    resp = client.post("/auth/refresh", headers={"X-CSRF-Token": csrf})
    assert resp.status_code == 200
    new_refresh = client.cookies.get("refresh_token")
    assert new_refresh != old_refresh

    # Reusing the rotated-out refresh token must fail.
    client.cookies.clear()
    client.cookies.set("refresh_token", old_refresh)
    client.cookies.set("csrf_token", csrf)
    reused = client.post("/auth/refresh", headers={"X-CSRF-Token": csrf})
    assert reused.status_code == 401


def test_logout_revokes_session(client: TestClient):
    client.post("/auth/register", json=REGISTER)
    csrf = client.cookies.get("csrf_token")
    assert client.post("/auth/logout", headers={"X-CSRF-Token": csrf}).status_code == 204
    assert client.get("/auth/me").status_code == 401


def test_csrf_blocks_cookie_mutation_without_header(client: TestClient):
    client.post("/auth/register", json=REGISTER)
    # Cookie-authenticated POST without the CSRF header is rejected.
    resp = client.post("/projects", json={"name": "X"})
    assert resp.status_code == 403
    assert resp.json()["code"] == "csrf_failed"


def test_csrf_allows_mutation_with_header(client: TestClient):
    client.post("/auth/register", json=REGISTER)
    csrf = client.cookies.get("csrf_token")
    resp = client.post("/projects", json={"name": "X"}, headers={"X-CSRF-Token": csrf})
    assert resp.status_code == 201
