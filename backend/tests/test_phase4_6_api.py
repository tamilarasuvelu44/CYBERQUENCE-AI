import os

os.environ["DATABASE_URL"] = "sqlite:///./test_cyberquence.db"

import pytest
from fastapi.testclient import TestClient

from app.database import Base, engine
from app.limiter import limiter
from app.main import app

USER = {"email": "a@example.com", "full_name": "Test User", "password": "SafePass12345", "accept_terms": True}
FEE1 = "Work from home data entry job, earn Rs 2500 per day. Pay Rs 500 registration fee to UPI rahul99@okaxis to confirm."
FEE2 = "HR Dept: offer ready. Deposit Rs 1500 training kit charges via UPI rahul99@okaxis immediately to get joining letter."


@pytest.fixture()
def client():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    limiter.reset()
    with TestClient(app) as c:
        yield c


def signup(client, email="a@example.com"):
    r = client.post("/api/auth/register", json={**USER, "email": email})
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_scan_contains_consequence_and_safety_sections(client):
    h = signup(client)
    r = client.post("/api/analyze/text", headers=h, json={"text": FEE1}).json()["result"]
    assert r["consequence"]["dimensions"] and r["safety"]["actions"] and r["identity"]["relationships"] is not None


def test_two_scans_with_same_upi_form_a_chain_and_second_report_shows_it(client):
    h = signup(client)
    client.post("/api/analyze/text", headers=h, json={"text": FEE1})
    second = client.post("/api/analyze/text", headers=h, json={"text": FEE2}).json()
    assert second["result"]["chain_summary"]["status"] == "likely_coordinated"
    chains = client.get("/api/threatchain", headers=h).json()
    assert len(chains) == 1
    d = client.get(f"/api/threatchain/{chains[0]['id']}", headers=h).json()
    assert d["comparison"]["connected_score"] > d["comparison"]["individual_max_score"] and d["graph"]["hubs"]
    rep = client.get(f"/api/reports/{second['id']}", headers=h).json()
    assert rep["chain"] and rep["findings"] and rep["assumptions"]


def test_chains_never_cross_users(client):
    a, b = signup(client, "a@example.com"), signup(client, "b@example.com")
    client.post("/api/analyze/text", headers=a, json={"text": FEE1})
    client.post("/api/analyze/text", headers=b, json={"text": FEE2})
    assert client.get("/api/threatchain", headers=a).json() == []
    assert client.get("/api/threatchain", headers=b).json() == []


def test_report_is_private_and_exports_escape_html(client):
    a, b = signup(client, "a@example.com"), signup(client, "b@example.com")
    aid = client.post("/api/analyze/text", headers=a, json={"text": FEE1 + " <script>alert(1)</script>"}).json()["id"]
    assert client.get(f"/api/reports/{aid}", headers=b).status_code == 404
    assert client.get(f"/api/reports/{aid}/export?format=html", headers=b).status_code == 404
    html = client.get(f"/api/reports/{aid}/export?format=html", headers=a)
    assert html.status_code == 200 and "<script>alert" not in html.text
    assert client.get(f"/api/reports/{aid}/export?format=md", headers=a).status_code == 200
    assert client.get(f"/api/reports/{aid}/export?format=exe", headers=a).status_code == 422


def test_trusted_contact_conflict_raises_identity_indicator(client):
    h = signup(client)
    t = client.post("/api/identity/trusted", headers=h, json={"org": "HDFC", "kind": "domain", "value": "https://www.hdfcbank.com/"})
    assert t.status_code == 201 and t.json()["value"] == "hdfcbank.com"
    r = client.post("/api/analyze/text", headers=h, json={"text": "HDFC ALERT: KYC pending. Update at http://hdfc-kyc-update.xyz/login"}).json()["result"]
    assert "identity_conflict" in {i["id"] for i in r["indicators"]}
    graph = client.get("/api/identity/graph", headers=h).json()
    assert any(e.get("status") == "conflicts_with_user_trusted_record" for e in graph["edges"])


def test_deleting_scan_removes_its_entities_and_chain(client):
    h = signup(client)
    a = client.post("/api/analyze/text", headers=h, json={"text": FEE1}).json()["id"]
    client.post("/api/analyze/text", headers=h, json={"text": FEE2})
    assert len(client.get("/api/threatchain", headers=h).json()) == 1
    client.delete(f"/api/history/{a}", headers=h)
    assert client.get("/api/threatchain", headers=h).json() == []


def test_unsaved_scan_stores_no_entities_but_still_has_report_sections(client):
    h = signup(client)
    client.put("/api/privacy", headers=h, json={"retention_days": 30, "save_history": False})
    r = client.post("/api/analyze/text", headers=h, json={"text": FEE1}).json()
    assert r["saved"] is False and r["result"]["safety"]["actions"]
    assert client.get("/api/identity/graph", headers=h).json()["nodes"] == []


def test_dashboard_history_search_and_profile(client):
    h = signup(client)
    client.post("/api/analyze/text", headers=h, json={"text": FEE1})
    d = client.get("/api/dashboard", headers=h).json()
    assert d["total_scans"] == 1 and len(d["daily"]) == 14 and d["entities"] >= 1
    assert len(client.get("/api/history?q=registration", headers=h).json()) == 1
    assert client.get("/api/history?q=zzzz", headers=h).json() == []
    assert client.put("/api/account/profile", headers=h, json={"full_name": "New Name"}).json()["full_name"] == "New Name"
    assert client.post("/api/account/password", headers=h, json={"current_password": "bad", "new_password": "NewPass123456"}).status_code == 403
    assert client.post("/api/account/password", headers=h, json={"current_password": USER["password"], "new_password": "NewPass123456"}).status_code == 204
    limiter.reset()
    assert client.post("/api/auth/login", json={"email": USER["email"], "password": "NewPass123456"}).status_code == 200


def test_export_includes_identifiers_and_account_deletion_cascades(client):
    h = signup(client)
    client.post("/api/analyze/text", headers=h, json={"text": FEE1})
    exp = client.get("/api/privacy/export", headers=h).json()
    assert any(i["value"] == "rahul99@okaxis" for i in exp["identifiers"])
    assert client.post("/api/privacy/delete-account", headers=h, json={"password": USER["password"], "confirm": "DELETE"}).status_code == 204


def test_manual_dismissal_removes_chain_and_can_be_restored(client):
    h = signup(client)
    a = client.post("/api/analyze/text", headers=h, json={"text": FEE1}).json()["id"]
    b = client.post("/api/analyze/text", headers=h, json={"text": FEE2}).json()["id"]
    assert len(client.get("/api/threatchain", headers=h).json()) == 1
    assert client.post("/api/threatchain/dismiss", headers=h, json={"event_a": a, "event_b": b}).status_code == 201
    assert client.get("/api/threatchain", headers=h).json() == []
    item = client.get("/api/threatchain/dismissed/list", headers=h).json()[0]
    assert client.delete(f"/api/threatchain/dismissed/{item['id']}", headers=h).status_code == 204
    assert len(client.get("/api/threatchain", headers=h).json()) == 1


def test_cannot_dismiss_someone_elses_scans(client):
    a, b = signup(client, "a@example.com"), signup(client, "b@example.com")
    x = client.post("/api/analyze/text", headers=a, json={"text": FEE1}).json()["id"]
    y = client.post("/api/analyze/text", headers=b, json={"text": FEE2}).json()["id"]
    assert client.post("/api/threatchain/dismiss", headers=a, json={"event_a": x, "event_b": y}).status_code == 404


def test_document_upload_end_to_end(client):
    import io
    from docx import Document
    h = signup(client)
    d = Document(); d.add_paragraph("Pay Rs 500 registration fee to UPI rahul99@okaxis to confirm your job")
    buf = io.BytesIO(); d.save(buf)
    r = client.post("/api/extract/document", headers=h, files={"file": ("offer.docx", buf.getvalue())})
    assert r.status_code == 200 and "registration fee" in r.json()["text"]
    scan = client.post("/api/analyze/multimodal", headers=h, json={"source": "document", "text": r.json()["text"], "flags": r.json()["flags"]})
    assert scan.status_code == 200 and scan.json()["kind"] == "document"
