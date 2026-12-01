"""Lightweight ML text classifier (TF-IDF + logistic regression). Loaded lazily from backend/models/."""
import logging
import re
from pathlib import Path

logger = logging.getLogger("cyberquence.ml")
MODEL_PATH = Path(__file__).resolve().parents[3] / "models" / "text_clf.joblib"
_model = None
_tried = False

_URL = re.compile(r"(?:https?://|www\.)\S+", re.I)


def normalize_for_ml(text: str) -> str:
    """Same function is used for training and inference: mask URLs, numbers and phone-like tokens."""
    t = _URL.sub(" urltoken ", text.lower())
    t = re.sub(r"\b[\w.\-]+@[a-z]{2,}\b", " upihandle ", t)
    t = re.sub(r"\d", "0", t)
    return re.sub(r"\s+", " ", t).strip()


def load_model():
    global _model, _tried
    if _tried:
        return _model
    _tried = True
    if not MODEL_PATH.exists():
        logger.warning("ML model not found at %s - running rules-only. Train it with: python -m ml.train", MODEL_PATH)
        return None
    try:
        import joblib
        _model = joblib.load(MODEL_PATH)
    except Exception:  # corrupted file or sklearn version mismatch
        logger.exception("Could not load ML model; running rules-only")
        _model = None
    return _model


def model_version() -> str:
    return "tfidf-lr (synthetic-v1)" if load_model() is not None else "none"


def predict_proba(text: str) -> float | None:
    m = load_model()
    if m is None:
        return None
    return float(m.predict_proba([normalize_for_ml(text)])[0][1])
