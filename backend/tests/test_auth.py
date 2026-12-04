from app.core.security import hash_token
from app.models import User, UserSession


def test_register_sets_secure_session_cookie(client):
    response = client.post(
        "/api/v1/auth/register",
        json={"email": "New@Example.com", "password": "long-enough-1", "full_name": "  Mona   Ali ", "preferred_locale": "ar"},
    )
    assert response.status_code == 201
    body = response.json()
    assert body["email"] == "new@example.com"
    assert body["full_name"] == "Mona Ali"
    assert "password" not in str(body)
    cookie = response.headers["set-cookie"]
    assert "qubico_session=" in cookie and "HttpOnly" in cookie and "SameSite=lax" in cookie
    assert client.get("/api/v1/users/me").json()["email"] == "new@example.com"


def test_session_token_is_stored_hashed(client, db):
    client.register()
    token = client.cookies.get("qubico_session")
    session = db.query(UserSession).one()
    assert session.token_hash == hash_token(token)
    assert token not in session.token_hash


def test_password_is_hashed_with_argon2(client, db):
    client.register(password="correct-horse-1")
    user = db.query(User).one()
    assert user.password_hash.startswith("$argon2")


def test_duplicate_email_rejected(client, make_client):
    client.register(email="dup@example.com")
    other = make_client()
    response = other.post(
        "/api/v1/auth/register", json={"email": "DUP@example.com", "password": "another-pass-1", "full_name": "Other"}
    )
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "email_taken"


def test_weak_input_validation(client):
    response = client.post("/api/v1/auth/register", json={"email": "not-an-email", "password": "short", "full_name": "A"})
    assert response.status_code == 422
    fields = {tuple(f["loc"]) for f in response.json()["error"]["details"]["fields"]}
    assert ("email",) in fields and ("password",) in fields and ("full_name",) in fields


def test_login_logout_and_session_revocation(client, make_client):
    client.register(email="a@example.com", password="correct-horse-1")
    other = make_client()
    bad = other.post("/api/v1/auth/login", json={"email": "a@example.com", "password": "wrong-password"})
    assert bad.status_code == 401 and bad.json()["error"]["code"] == "invalid_credentials"
    unknown = other.post("/api/v1/auth/login", json={"email": "nobody@example.com", "password": "wrong-password"})
    assert unknown.status_code == 401 and unknown.json()["error"]["code"] == "invalid_credentials"

    ok = other.post("/api/v1/auth/login", json={"email": "A@example.com", "password": "correct-horse-1"})
    assert ok.status_code == 200
    token = other.cookies.get("qubico_session")
    assert other.post("/api/v1/auth/logout").status_code == 204
    # The old token no longer works even if a client kept it.
    replay = make_client()
    replay.cookies.set("qubico_session", token)
    response = replay.get("/api/v1/users/me")
    assert response.status_code == 401 and response.json()["error"]["code"] == "session_expired"
    # The first session is unaffected.
    assert client.get("/api/v1/users/me").status_code == 200


def test_protected_routes_require_authentication(client):
    for path in ("/api/v1/users/me", "/api/v1/business/workspaces", "/api/v1/career/profile", "/api/v1/assistant/conversations"):
        response = client.get(path)
        assert response.status_code == 401, path
        assert response.json()["error"]["code"] == "not_authenticated"


def test_csrf_token_required_for_state_changes(app):
    from fastapi.testclient import TestClient

    raw = TestClient(app)
    response = raw.post("/api/v1/auth/register", json={"email": "x@example.com", "password": "long-enough-1", "full_name": "X Y"})
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "csrf_failed"
    raw.get("/api/v1/auth/csrf")
    response = raw.post(
        "/api/v1/auth/register",
        headers={"X-CSRF-Token": "forged"},
        json={"email": "x@example.com", "password": "long-enough-1", "full_name": "X Y"},
    )
    assert response.status_code == 403


def test_password_reset_flow(client, make_client, monkeypatch):
    client.register(email="reset@example.com", password="old-password-1")
    sent = {}
    monkeypatch.setattr("app.services.email.send_password_reset", lambda email, link: sent.update(email=email, link=link))
    anon = make_client()
    assert anon.post("/api/v1/auth/password-reset/request", json={"email": "reset@example.com"}).status_code == 202
    # Unknown emails get the same response and send nothing.
    before = dict(sent)
    assert anon.post("/api/v1/auth/password-reset/request", json={"email": "ghost@example.com"}).status_code == 202
    assert sent == before
    token = sent["link"].split("token=")[1]

    assert (
        anon.post("/api/v1/auth/password-reset/confirm", json={"token": token, "new_password": "new-password-1"}).status_code
        == 204
    )
    # Token is single use, and existing sessions were revoked.
    again = anon.post("/api/v1/auth/password-reset/confirm", json={"token": token, "new_password": "other-password-1"})
    assert again.json()["error"]["code"] == "reset_token_invalid"
    assert client.get("/api/v1/users/me").status_code == 401
    assert anon.post("/api/v1/auth/login", json={"email": "reset@example.com", "password": "new-password-1"}).status_code == 200


def test_change_password_revokes_other_sessions(client, make_client):
    client.register(email="c@example.com", password="first-password-1")
    second = make_client()
    second.post("/api/v1/auth/login", json={"email": "c@example.com", "password": "first-password-1"})
    wrong = client.post("/api/v1/users/me/password", json={"current_password": "nope", "new_password": "second-password-1"})
    assert wrong.status_code == 400
    assert (
        client.post(
            "/api/v1/users/me/password", json={"current_password": "first-password-1", "new_password": "second-password-1"}
        ).status_code
        == 204
    )
    assert client.get("/api/v1/users/me").status_code == 200
    assert second.get("/api/v1/users/me").status_code == 401


def test_update_profile_locale(user_client):
    response = user_client.patch("/api/v1/users/me", json={"preferred_locale": "ar", "full_name": "Omar  Hassan"})
    assert response.json()["preferred_locale"] == "ar"
    assert response.json()["full_name"] == "Omar Hassan"


def test_login_rate_limited(client, settings):
    client.register(email="rl@example.com")
    for _ in range(settings.rate_limit_auth_per_minute):
        client.post("/api/v1/auth/login", json={"email": "rl@example.com", "password": "wrong-pass"})
    response = client.post("/api/v1/auth/login", json={"email": "rl@example.com", "password": "wrong-pass"})
    assert response.status_code == 429
    assert response.json()["error"]["code"] == "rate_limited"


def test_account_deletion_removes_data_and_files(user_client, workspace, db, settings):
    from tests.conftest import DEMO_CSV, upload

    upload(user_client, workspace["id"], "demo.csv", DEMO_CSV.read_bytes())
    stored = list(settings.storage_dir.rglob("*.csv"))
    assert stored
    assert user_client.request("DELETE", "/api/v1/users/me", json={"password": "wrong"}).status_code == 400
    assert user_client.request("DELETE", "/api/v1/users/me", json={"password": "correct-horse-1"}).status_code == 204
    assert db.query(User).count() == 0
    from app.models import BusinessWorkspace, UploadedDataset

    assert db.query(BusinessWorkspace).count() == 0
    assert db.query(UploadedDataset).count() == 0
    assert not any(p.exists() for p in stored)


def test_data_export_contains_only_own_data(user_client, make_client, workspace):
    other = make_client()
    other.register(email="other@example.com")
    other.post("/api/v1/business/workspaces", json={"name": "Other Shop"})
    export = user_client.get("/api/v1/users/me/export").json()
    assert [w["name"] for w in export["workspaces"]] == ["Test Shop"]
    assert export["user"]["email"] == "user@example.com"


def test_errors_carry_request_id(client):
    response = client.get("/api/v1/users/me")
    assert response.headers["X-Request-ID"] == response.json()["error"]["request_id"]
