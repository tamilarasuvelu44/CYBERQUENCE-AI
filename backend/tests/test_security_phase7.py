import os

os.environ["DATABASE_URL"] = "sqlite:///./test_cyberquence.db"

import pytest
from fastapi.testclient import TestClient

from app.database import Base, SessionLocal, engine
from app.limiter import limiter
from app.main import app
from app.maintenance import purge_expired
from app.models import Analysis, AuditEvent, User, utcnow
from datetime import timedelta

USER = {"email": "a@example.com", "full_name": "Test User", "password": "SafePass12345", "accept_terms": True}


@pytest.fixture()
def client():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    limiter.reset()
    with TestClient(app) as c:
        yield c


def bearer(client, email="a@example.com"):
    r = client.post("/api/auth/register", json={**USER, "email": email})
    client.cookies.clear()
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_security_headers_present(client):
    r = client.get("/api/health")
    assert r.headers["x-content-type-options"] == "nosniff"
    assert r.headers["x-frame-options"] == "DENY"
    assert "default-src 'none'" in r.headers["content-security-policy"]
    assert r.headers["cache-control"] == "no-store" and r.headers["x-request-id"]


def test_login_sets_httponly_cookie_and_cookie_session_works(client):
    r = client.post("/api/auth/register", json=USER)
    assert "httponly" in r.headers["set-cookie"].lower()
    assert client.get("/api/auth/me").status_code == 200  # cookie jar carries the session


def test_csrf_required_for_cookie_sessions(client):
    client.post("/api/auth/register", json=USER)
    body = {"text": "Pay Rs 500 registration fee to confirm your work from home job"}
    assert client.post("/api/analyze/text", json=body).status_code == 403            # cookie only, no CSRF header
    assert client.post("/api/analyze/text", json=body, headers={"X-CSRF-Token": "wrong"}).status_code == 403
    token = client.cookies.get("cq_csrf")
    assert client.post("/api/analyze/text", json=body, headers={"X-CSRF-Token": token}).status_code == 200


def test_account_lockout_after_repeated_failures(client):
    client.post("/api/auth/register", json=USER)
    client.cookies.clear()
    codes = []
    for _ in range(6):
        limiter.reset()
        codes.append(client.post("/api/auth/login", json={"email": USER["email"], "password": "WrongPass12345"}).status_code)
    assert codes[:5] == [401] * 5 and codes[5] == 429
    limiter.reset()
    assert client.post("/api/auth/login", json={"email": USER["email"], "password": USER["password"]}).status_code == 429


def test_admin_endpoints_forbidden_for_normal_users(client):
    h = bearer(client)
    assert client.get("/api/admin/stats", headers=h).status_code == 403
    assert client.get("/api/admin/audit", headers=h).status_code == 403
    assert client.get("/api/admin/stats").status_code == 401


def test_admin_can_see_counts_not_content(client):
    h = bearer(client)
    with SessionLocal() as db:
        u = db.query(User).first(); u.role = "admin"; db.commit()
    client.post("/api/analyze/text", headers=h, json={"text": "Pay Rs 500 registration fee to confirm your work from home job"})
    stats = client.get("/api/admin/stats", headers=h).json()
    assert stats["analyses"] == 1 and "preview" not in str(stats)
    events = client.get("/api/admin/audit", headers=h).json()
    assert {"register", "scan_created"} <= {e["event"] for e in events}
    assert "registration fee" not in str(events)  # audit trail carries no content


def test_privacy_settings_and_unsaved_scans(client):
    h = bearer(client)
    r = client.put("/api/privacy", headers=h, json={"retention_days": 7, "save_history": False})
    assert r.status_code == 200
    scan = client.post("/api/analyze/text", headers=h, json={"text": "Hey are we still meeting for lunch tomorrow?"})
    assert scan.status_code == 200 and scan.json()["saved"] is False
    assert client.get("/api/history", headers=h).json() == []
    assert client.put("/api/privacy", headers=h, json={"retention_days": 5, "save_history": True}).status_code == 422


def test_export_contains_only_own_data(client):
    a, b = bearer(client, "a@example.com"), bearer(client, "b@example.com")
    client.post("/api/analyze/url", headers=a, json={"url": "http://192.168.1.1/login"})
    exp = client.get("/api/privacy/export", headers=b).json()
    assert exp["account"]["email"] == "b@example.com" and exp["analyses"] == []
    assert "password" not in str(exp).replace("Passwords are stored", "")
    mine = client.get("/api/privacy/export", headers=a).json()
    assert len(mine["analyses"]) == 1


def test_delete_account_requires_password_and_anonymises_audit(client):
    h = bearer(client)
    assert client.post("/api/privacy/delete-account", headers=h, json={"password": "nope", "confirm": "DELETE"}).status_code == 403
    assert client.post("/api/privacy/delete-account", headers=h, json={"password": USER["password"], "confirm": "DELETE"}).status_code == 204
    assert client.get("/api/auth/me", headers=h).status_code == 401
    with SessionLocal() as db:
        assert db.query(AuditEvent).filter(AuditEvent.event == "register").first().user_id is None


def test_retention_purge_deletes_only_expired(client):
    bearer(client)
    with SessionLocal() as db:
        u = db.query(User).first(); u.retention_days = 7
        for age in (1, 30):
            db.add(Analysis(user_id=u.id, kind="text", input_preview="x", input_sha256="0" * 64, label="low_risk",
                            risk_score=0.0, result={}, model_version="t", created_at=utcnow() - timedelta(days=age)))
        db.commit()
        assert purge_expired(db)["scans_deleted"] == 1
        assert db.query(Analysis).count() == 1


def test_docs_hidden_only_in_production_flag_exists():
    from app.config import Settings
    s = Settings(environment="production", secret_key="x" * 40, database_url="postgres://u:p@h/db")
    assert s.database_url.startswith("postgresql+psycopg://") and s.secure_cookies and not s.create_tables
    with pytest.raises(RuntimeError):
        Settings(environment="production").check_production_ready()


def test_direct_database_url_is_normalised_and_used_for_migrations():
    from app.config import Settings
    s = Settings(
        database_url="postgres://app:secret@pooler.example.com:6543/app",
        direct_url="postgres://app:secret@pooler.example.com:5432/app",
    )
    assert s.database_url.startswith("postgresql+psycopg://")
    assert s.migration_database_url.endswith(":5432/app")
