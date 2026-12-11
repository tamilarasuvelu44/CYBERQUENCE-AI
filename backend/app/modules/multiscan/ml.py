"""Lightweight ML text classifier (TF-IDF + logistic regression). Loaded lazily from backend/models/."""

import logging
import re
from pathlib import Path

logger = logging.getLogger("cyberquence.ml")
MODEL_PATH = Path(__file__).resolve().parents[3] / "models" / "text_clf.joblib"
URL_MODEL_PATH = Path(__file__).resolve().parents[3] / "models" / "url_clf.joblib"
SCREENSHOT_MODEL_PATH = (
    Path(__file__).resolve().parents[3] / "models" / "screenshot_clf.joblib"
)
_model = None
_tried = False
_url_model = None
_url_tried = False
_screenshot_model = None
_screenshot_tried = False

_URL = re.compile(r"(?:https?://|www\.)\S+", re.IGNORECASE)


def normalize_for_ml(text: str) -> str:
    """Same function is used for training and inference: mask URLs, numbers and phone-like tokens."""
    t = _URL.sub(" urltoken ", text.lower())
    t = re.sub(r"\b[\w.\-]+@[a-z]{2,}\b", " upihandle ", t)
    t = re.sub(r"\d", "0", t)
    return re.sub(r"\s+", " ", t).strip()


def normalize_url_for_ml(url: str) -> str:
    return re.sub(r"\s+", " ", (url or "").strip().lower())


def normalize_screenshot_text(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").lower()).strip()


def _load_artifact(path: Path, logger_name: str) -> object | None:
    if not path.exists():
        return None
    try:
        import joblib

        return joblib.load(path)
    except Exception:
        logger.exception("Could not load ML model at %s", path)
        return None


def load_model():
    global _model, _tried
    if _tried:
        return _model
    _tried = True
    if not MODEL_PATH.exists():
        logger.warning(
            "ML model not found at %s - running rules-only. Train it with: python -m ml.train",
            MODEL_PATH,
        )
        return None
    try:
        import joblib

        _model = joblib.load(MODEL_PATH)
    except Exception:  # corrupted file or sklearn version mismatch
        logger.exception("Could not load ML model; running rules-only")
        _model = None
    return _model


def load_url_model():
    global _url_model, _url_tried
    if _url_tried:
        return _url_model
    _url_tried = True
    _url_model = _load_artifact(URL_MODEL_PATH, "url")
    return _url_model


def load_screenshot_model():
    global _screenshot_model, _screenshot_tried
    if _screenshot_tried:
        return _screenshot_model
    _screenshot_tried = True
    _screenshot_model = _load_artifact(SCREENSHOT_MODEL_PATH, "screenshot")
    return _screenshot_model


def model_version() -> str:
    versions = []
    if load_model() is not None:
        versions.append("text-tfidf-lr")
    if load_url_model() is not None:
        versions.append("url-char-tfidf-lr")
    if load_screenshot_model() is not None:
        versions.append("screenshot-ocr-tfidf-lr")
    return "+".join(versions) if versions else "none"


def predict_proba(text: str) -> float | None:
    m = load_model()
    if m is None:
        return None
    return float(m.predict_proba([normalize_for_ml(text)])[0][1])


def predict_url_proba(url: str) -> float | None:
    m = load_url_model()
    if m is None:
        return None
    return float(m.predict_proba([normalize_url_for_ml(url)])[0][1])


def has_screenshot_model() -> bool:
    return load_screenshot_model() is not None


def predict_screenshot_proba(text: str) -> float | None:
    m = load_screenshot_model()
    if m is None:
        return None
    return float(m.predict_proba([normalize_screenshot_text(text)])[0][1])



def status() -> dict:
    text_meta = MODEL_PATH.with_name(
        MODEL_PATH.stem + ".meta.json"
    )

    url_meta = URL_MODEL_PATH.with_name(
        URL_MODEL_PATH.stem + ".meta.json"
    )

    screenshot_meta = SCREENSHOT_MODEL_PATH.with_name(
        SCREENSHOT_MODEL_PATH.stem + ".meta.json"
    )

    try:
        from .urlbert_detector import model_status
        urlbert_info = model_status()
    except Exception:
        logger.exception("Could not inspect URLBERT status")
        urlbert_info = {
            "model": "URLBERT-Tiny-v6 (PhiUSIIL phishing head)",
            "available": False,
            "loaded": False,
            "path": None,
            "device": "cpu"
        }

    versions = [
        v for v in model_version().split(" + ")
        if v and v != "none"
    ]

    if urlbert_info["available"]:
        versions.append("urlbert-tiny-v6-phiusiil")

    return {
        "message": {
            "loaded": load_model() is not None,
            "path": str(MODEL_PATH),
            "metadata_present": text_meta.exists(),
        },
        "url": {
            "loaded": load_url_model() is not None,
            "path": str(URL_MODEL_PATH),
            "metadata_present": url_meta.exists(),
        },
        "urlbert": urlbert_info,
        "screenshot": {
            "loaded": load_screenshot_model() is not None,
            "path": str(SCREENSHOT_MODEL_PATH),
            "metadata_present": screenshot_meta.exists(),
        },
        "model_version": " + ".join(versions) if versions else "none",
    }
