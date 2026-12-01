"""Pure-Python tests of the detection engine (no database or web server needed)."""
from app.modules.multiscan import analyze_email, analyze_text, analyze_url
from app.modules.multiscan.url_features import registrable_domain

RULES_ONLY = lambda _t: None  # noqa: E731  (keeps these tests independent of the trained model)


def ids(res):
    return {i["id"] for i in res["indicators"]}


def test_legit_otp_with_warning_is_low_risk():
    r = analyze_text("Your OTP for login is 482913. Do not share it with anyone. Valid for 10 minutes.", RULES_ONLY)
    assert r["label"] == "low_risk" and "credential_request" not in ids(r)


def test_otp_request_is_flagged():
    r = analyze_text("This is SBI fraud team. Share the OTP you received to cancel the transaction immediately.", RULES_ONLY)
    assert "credential_request" in ids(r) and r["label"] in ("suspicious", "high_risk")


def test_urgency_alone_is_never_high_risk():
    r = analyze_text("URGENT!!! Act now, today only, reply immediately within 2 hours!!!", RULES_ONLY)
    assert r["label"] != "high_risk" and not any(i["strong"] for i in r["indicators"])


def test_job_fee_scam_high_risk():
    r = analyze_text("Work from home data entry job, earn Rs 2500 per day. Pay Rs 500 registration fee to confirm your slot.", RULES_ONLY)
    assert r["label"] == "high_risk" and "advance_fee" in ids(r)


def test_normal_friend_message_low_risk():
    assert analyze_text("Hey are we still meeting for lunch tomorrow?", RULES_ONLY)["label"] == "low_risk"


def test_too_short_is_unable_to_determine():
    r = analyze_text("hi", RULES_ONLY)
    assert r["label"] == "unable_to_determine" and r["risk_score"] is None


def test_ml_cannot_force_high_risk_without_strong_indicator():
    r = analyze_text("Please see the attached note about tomorrow.", lambda _t: 0.95)
    assert r["label"] != "high_risk"


def test_big_disagreement_gives_unable_to_determine():
    r = analyze_text("Pay Rs 500 registration fee immediately to confirm your work from home data entry job slot.", lambda _t: 0.02)
    assert r["label"] == "unable_to_determine"


def test_url_lookalike_and_official():
    assert "url_lookalike" in ids(analyze_url("http://amaz0n-secure.com/login"))
    assert analyze_url("https://www.amazon.in/orders")["label"] == "low_risk"
    assert analyze_url("https://sbi.co.in")["label"] == "low_risk"


def test_url_ip_and_invalid():
    assert "url_ip_host" in ids(analyze_url("http://192.168.4.5/verify"))
    assert analyze_url("http://")["label"] == "unable_to_determine"


def test_registrable_domain():
    assert registrable_domain("www.onlinesbi.sbi") == "onlinesbi.sbi"
    assert registrable_domain("a.b.example.co.in") == "example.co.in"


EML = """From: "SBI Support" <alerts@secure-mail-help.top>
Reply-To: help@other.example
Subject: Account notice
Authentication-Results: mx.example; spf=fail; dkim=none
Content-Type: text/html

<html><body>Your account will be suspended. <a href="http://evil.example/x">www.sbi.co.in</a></body></html>"""


def test_email_headers_and_link_mismatch():
    r = analyze_email(EML, RULES_ONLY)
    assert {"email_display_name_brand", "email_link_text_mismatch", "email_auth_fail"} <= ids(r)
    assert r["label"] == "high_risk"


def test_email_executable_attachment_is_not_opened():
    eml = ("From: a@b.example\nSubject: invoice\nContent-Type: multipart/mixed; boundary=XX\n\n--XX\n"
           "Content-Type: text/plain\n\nPlease see the attached invoice.\n--XX\n"
           "Content-Type: application/octet-stream\nContent-Disposition: attachment; filename=\"invoice.pdf.exe\"\n"
           "Content-Transfer-Encoding: base64\n\nTVqQAAMAAAAEAAAA\n--XX--\n")
    assert "email_double_ext" in ids(analyze_email(eml, RULES_ONLY))


def test_tamil_text_is_never_called_low_risk():
    r = analyze_text("உங்கள் வங்கி கணக்கு இன்று முடக்கப்படும் உடனடியாக சரிபார்க்கவும்", RULES_ONLY)
    assert r["label"] == "unable_to_determine" and any("Tamil" in m for m in r["missing_evidence"])
