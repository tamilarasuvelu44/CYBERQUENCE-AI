"""Local URLBERT v6 inference with no model-hub access at runtime."""

import importlib.util
import os
from pathlib import Path
from threading import Lock

MODEL_DIR = Path(__file__).resolve().parents[3] / "models" / "url_model"
HEAD_DIR = MODEL_DIR / "heads" / "phiusiil_phishing_url"

_tokenizer = None
_model = None
_load_lock = Lock()


def _is_model_file(path: Path) -> bool:
    """Reject missing files and unhydrated Git LFS pointer text files."""
    try:
        if path.stat().st_size <= 132:
            return False
        with path.open("rb") as model_file:
            return not model_file.read(128).startswith(
                b"version https://git-lfs.github.com/spec/v1"
            )
    except OSError:
        return False


def load_urlbert():
    global _tokenizer, _model

    if _model is not None:
        return _tokenizer, _model

    with _load_lock:
        if _model is not None:
            return _tokenizer, _model

        encoder_weights = MODEL_DIR / "model.safetensors"
        head_weights = HEAD_DIR / "model.safetensors"
        if not _is_model_file(encoder_weights):
            raise FileNotFoundError(f"Missing URLBERT encoder weights: {encoder_weights}")
        if not _is_model_file(head_weights):
            raise FileNotFoundError(f"Missing URLBERT phishing head weights: {head_weights}")

        # Import only for URL prediction; the rest of the API remains lightweight.
        os.environ.setdefault("USE_HUB_KERNELS", "0")
        import torch
        from transformers import AutoModelForSequenceClassification, AutoTokenizer

        _tokenizer = AutoTokenizer.from_pretrained(
            str(MODEL_DIR), local_files_only=True, use_fast=True
        )
        # The repository head's loader otherwise fetches its encoder by Hub ID.
        # Override that config with the bundled encoder so runtime needs no network.
        _model = AutoModelForSequenceClassification.from_pretrained(
            str(HEAD_DIR),
            trust_remote_code=True,
            local_files_only=True,
            encoder_name_or_path=str(MODEL_DIR),
        )
        _model.to("cpu")
        _model.eval()

        if _model.config.num_labels != 2:
            _model = None
            _tokenizer = None
            raise ValueError("Expected a two-class URL phishing head")

    return _tokenizer, _model


def predict_url(url: str) -> dict:
    if not isinstance(url, str) or not url.strip():
        raise ValueError("URL cannot be empty")

    tokenizer, model = load_urlbert()
    import torch

    inputs = tokenizer(
        url.strip(),
        return_tensors="pt",
        truncation=True,
        max_length=256
    )

    with torch.inference_mode():
        outputs = model(**inputs)
        probabilities = torch.softmax(
            outputs.logits, dim=-1
        )[0]

    predicted_index = int(
        torch.argmax(probabilities).item()
    )

    labels = {0: "phishing", 1: "legitimate"}

    return {
        "url": url,
        "label": labels[predicted_index],
        "confidence_percent": round(
            probabilities[predicted_index].item() * 100, 2
        ),
        "scores": {
            "legitimate": round(probabilities[0].item(), 4),
            "phishing": round(probabilities[1].item(), 4)
        },
        "model": "URLBERT-Tiny-v6 (PhiUSIIL phishing head)"
    }

def model_status() -> dict:
    available = all(path.is_file() for path in (
        MODEL_DIR / "config.json",
        MODEL_DIR / "tokenizer.json",
        HEAD_DIR / "config.json",
    )) and _is_model_file(MODEL_DIR / "model.safetensors") and _is_model_file(
        HEAD_DIR / "model.safetensors"
    )

    dependencies_available = (
        importlib.util.find_spec("torch") is not None
        and importlib.util.find_spec("transformers") is not None
    )
    available = available and dependencies_available

    return {
        "model": "URLBERT-Tiny-v6 (PhiUSIIL phishing head)",
        "available": available,
        "loaded": _model is not None and _tokenizer is not None,
        "path": str(MODEL_DIR),
        "device": "cpu"
    }
