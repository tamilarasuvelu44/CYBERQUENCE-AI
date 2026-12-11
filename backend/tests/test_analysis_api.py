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


def signup(client, email):
    r = client.post("/api/auth/register", json={"email": email, "full_name": "Test User",
                                                  "password": "SafePass12345", "accept_terms": True})
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_requires_login(client):
    assert client.post("/api/analyze/text", json={"text": "hello there friend"}).status_code == 401


def test_scan_and_history_roundtrip(client):
    h = signup(client, "a@example.com")
    r = client.post("/api/analyze/text", headers=h, json={"text": "Pay Rs 500 registration fee to confirm your work from home job slot"})
    assert r.status_code == 200 and r.json()["label"] in ("suspicious", "high_risk", "unable_to_determine")
    aid = r.json()["id"]
    assert client.get("/api/history", headers=h).json()[0]["id"] == aid
    assert client.get(f"/api/history/{aid}", headers=h).status_code == 200
    assert client.delete(f"/api/history/{aid}", headers=h).status_code == 204
    assert client.get("/api/history", headers=h).json() == []


def test_users_cannot_see_each_others_history(client):
    a, b = signup(client, "a@example.com"), signup(client, "b@example.com")
    aid = client.post("/api/analyze/url", headers=a, json={"url": "http://192.168.1.1/login"}).json()["id"]
    assert client.get(f"/api/history/{aid}", headers=b).status_code == 404
    assert client.delete(f"/api/history/{aid}", headers=b).status_code == 404
    assert client.get("/api/history", headers=b).json() == []


def test_input_validation(client):
    h = signup(client, "a@example.com")
    assert client.post("/api/analyze/text", headers=h, json={"text": ""}).status_code == 422
    assert client.post("/api/analyze/text", headers=h, json={"text": "x" * 10_001}).status_code == 422
    assert client.post("/api/analyze/url", headers=h, json={"url": "y" * 3000}).status_code == 422


def test_upload_rejects_wrong_file_type_and_requires_login(client):
    assert client.post("/api/extract/pdf", files={"file": ("a.pdf", b"x")}).status_code == 401
    h = signup(client, "a@example.com")
    # an executable renamed to .png must be refused on content, not on name
    r = client.post("/api/extract/image", headers=h, files={"file": ("photo.png", b"MZ\x90\x00" + b"0" * 200, "image/png")})
    assert r.status_code == 415
    assert client.post("/api/extract/pdf", headers=h, files={"file": ("a.pdf", b"")}).status_code in (400, 422)  # empty file


def test_combined_ocr_report_runs_real_fusion_pipeline(client, monkeypatch):
    from app.routers import extract
    from PIL import Image
    import io
    h = signup(client, "ocr@example.com")
    image = io.BytesIO()
    Image.new("RGB", (40, 40), "white").save(image, "PNG")
    monkeypatch.setattr(extract.images, "decode_image", lambda _data: object())
    monkeypatch.setattr(extract.images, "read_qr", lambda _arr: [])
    monkeypatch.setattr(extract.images, "run_ocr", lambda _arr: (
        "Urgent: Share your OTP to verify your account at https://secure-login.example.com", .91, "rapidocr"
    ))
    response = client.post("/api/ocr/analyze", headers=h, files={"file": ("shot.png", image.getvalue(), "image/png")})
    assert response.status_code == 200, response.text
    report = response.json()
    assert report["ocr_status"] == "completed"
    assert report["ocr_engine"] == "rapidocr"
    assert "OTP" in report["extracted_text"]
    assert report["detected_urls"] and report["analysis"]["kind"] == "image"
    assert report["risk_level"] in {"LOW", "MEDIUM", "HIGH", "CRITICAL", "UNDETERMINED"}


def test_ocr_report_requires_auth_and_reports_ocr_availability(client):
    assert client.post("/api/ocr/analyze", files={"file": ("a.png", b"x")}).status_code == 401
    health = client.get("/api/health").json()
    assert "ocr" in health and "available" in health["ocr"] and "models" in health


def test_multimodal_analysis_saved_and_flags_whitelisted(client):
    h = signup(client, "a@example.com")
    body = {"source": "pdf", "text": "Please review this invoice.", "flags": ["pdf_javascript", "made_up"]}
    r = client.post("/api/analyze/multimodal", headers=h, json=body)
    assert r.status_code == 200 and r.json()["kind"] == "pdf"
    ids = {i["id"] for i in r.json()["result"]["indicators"]}
    assert "pdf_javascript" in ids and "made_up" not in ids
    assert client.post("/api/analyze/multimodal", headers=h, json={"source": "pdf", "text": " "}).status_code == 422
