from pathlib import Path

from app.modules.multiscan import analyzer
from app.modules.multiscan import ml
from app.modules.multiscan.fusion import fuse


def test_classifier_artifacts_use_backend_models_directory():
    expected_directory = Path(__file__).resolve().parents[1] / "models"
    assert ml.MODEL_PATH.parent == expected_directory
    assert ml.URL_MODEL_PATH.parent == expected_directory
    assert ml.SCREENSHOT_MODEL_PATH.parent == expected_directory


def test_url_model_is_used_as_a_supporting_signal(monkeypatch):
    monkeypatch.setattr(ml, "predict_url_proba", lambda _url: 0.91)
    monkeypatch.setattr(
        "app.modules.multiscan.urlbert_detector.predict_url",
        lambda _url: (_ for _ in ()).throw(RuntimeError("URLBERT unavailable")),
    )
    result = analyzer.analyze_url("https://example.org/account/verify")
    assert result["url_models"]["url_tfidf_lr"]["phishing_score"] == 0.91
    assert result["scores"]["ml"] == 0.91
    # Existing evidence gate prevents a model score alone from producing high risk.
    assert result["label"] != "high_risk"


def test_url_rules_only_fallback_when_url_model_missing(monkeypatch):
    monkeypatch.setattr(ml, "predict_url_proba", lambda _url: None)
    monkeypatch.setattr(
        "app.modules.multiscan.urlbert_detector.predict_url",
        lambda _url: (_ for _ in ()).throw(RuntimeError("URLBERT unavailable")),
    )
    result = analyzer.analyze_url("https://example.org/")
    assert result["scores"]["ml"] is None
    assert any("URL TF-IDF model" in item for item in result["missing_evidence"])


def test_screenshot_model_is_selected_when_available(monkeypatch):
    seen = {}
    def fake_predict(text):
        seen["text"] = text
        return 0.77

    monkeypatch.setattr(ml, "has_screenshot_model", lambda: True)
    monkeypatch.setattr(ml, "predict_screenshot_proba", fake_predict)
    result = fuse("image", "Your account will be blocked, verify your KYC immediately",
                  [], [], 0.95)
    assert seen["text"].startswith("Your account")
    assert result["scores"]["ml"] == 0.77


def test_screenshot_falls_back_to_general_text_model_with_warning(monkeypatch):
    monkeypatch.setattr(ml, "has_screenshot_model", lambda: False)
    monkeypatch.setattr(ml, "predict_proba", lambda _text: 0.2)
    result = fuse("image", "This is a screenshot containing a normal welcome message.",
                  [], [], 0.95)
    assert result["scores"]["ml"] == 0.2
    assert any("general message model" in item for item in result["missing_evidence"])
