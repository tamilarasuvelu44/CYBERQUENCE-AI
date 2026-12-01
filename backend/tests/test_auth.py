import os

os.environ["DATABASE_URL"] = "sqlite:///./test_cyberquence.db"

import pytest
from fastapi.testclient import TestClient

from app.database import Base, engine
from app.limiter import limiter
from app.main import app


@pytest.fixture()
def client():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    limiter.reset()
    with TestClient(app) as c:
        yield c


USER = {"email": "Tamil@Example.com", "full_name": "Tamil V", "password": "SafePass12345", "accept_terms": True}


def test_health(client):
    assert client.get("/api/health").json()["status"] == "ok"


def test_register_login_me(client):
    assert client.post("/api/auth/register", json=USER).status_code == 201
    r = client.post("/api/auth/login", json={"email": "tamil@example.com", "password": USER["password"]})
    assert r.status_code == 200
    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {r.json()['access_token']}"})
    assert me.status_code == 200 and me.json()["email"] == "tamil@example.com"


def test_duplicate_email_rejected(client):
    client.post("/api/auth/register", json=USER)
    assert client.post("/api/auth/register", json=USER).status_code == 409


def test_weak_password_and_missing_consent(client):
    assert client.post("/api/auth/register", json={**USER, "password": "short"}).status_code == 422
    assert client.post("/api/auth/register", json={**USER, "accept_terms": False}).status_code == 422


def test_wrong_password(client):
    client.post("/api/auth/register", json=USER)
    r = client.post("/api/auth/login", json={"email": USER["email"], "password": "WrongPass12345"})
    assert r.status_code == 401


def test_me_requires_token(client):
    assert client.get("/api/auth/me").status_code == 401


def test_delete_account(client):
    token = client.post("/api/auth/register", json=USER).json()["access_token"]
    h = {"Authorization": f"Bearer {token}"}
    r = client.post("/api/privacy/delete-account", headers=h, json={"password": USER["password"], "confirm": "DELETE"})
    assert r.status_code == 204
    assert client.get("/api/auth/me", headers=h).status_code == 401
