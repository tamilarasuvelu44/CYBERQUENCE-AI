import os

os.environ["USE_HUB_KERNELS"] = "0"
from pathlib import Path

import torch
from transformers import BertTokenizer, BertForSequenceClassification

MODEL_DIR = (
    Path(__file__).resolve().parents[3]
    / "models"
    / "urlbert_tiny_v4"
)

_tokenizer = None
_model = None


def load_urlbert():
    global _tokenizer, _model

    if _model is not None:
        return _tokenizer, _model

    if not (MODEL_DIR / "vocab.txt").exists():
        raise FileNotFoundError(
            f"Missing tokenizer vocabulary: {MODEL_DIR / 'vocab.txt'}"
        )

    if not (MODEL_DIR / "model.safetensors").exists():
        raise FileNotFoundError(
            f"Missing model weights: {MODEL_DIR / 'model.safetensors'}"
        )

    print("Loading Python BERT tokenizer...")

    # BertTokenizer is the slow Python implementation.
    _tokenizer = BertTokenizer.from_pretrained(
        str(MODEL_DIR),
        local_files_only=True
    )

    print("Loading URLBERT model...")

    _model = BertForSequenceClassification.from_pretrained(
        str(MODEL_DIR),
        local_files_only=True
    )

    _model.to("cpu")
    _model.eval()

    if _model.config.num_labels != 2:
        raise ValueError("Expected a two-class classification model")

    print("URLBERT loaded successfully!")

    return _tokenizer, _model


def predict_url(url: str) -> dict:
    if not isinstance(url, str) or not url.strip():
        raise ValueError("URL cannot be empty")

    tokenizer, model = load_urlbert()

    inputs = tokenizer(
        url.strip(),
        return_tensors="pt",
        truncation=True,
        max_length=64
    )

    with torch.inference_mode():
        outputs = model(**inputs)
        probabilities = torch.softmax(
            outputs.logits, dim=-1
        )[0]

    predicted_index = int(
        torch.argmax(probabilities).item()
    )

    labels = {
        0: "legitimate",
        1: "phishing"
    }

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
        "model": "URLBERT-Tiny-v4"
    }

def model_status() -> dict:
    available = all(
        (MODEL_DIR / filename).is_file()
        for filename in (
            "config.json",
            "vocab.txt",
            "model.safetensors"
        )
    )

    return {
        "model": "URLBERT-Tiny-v4",
        "available": available,
        "loaded": _model is not None and _tokenizer is not None,
        "path": str(MODEL_DIR),
        "device": "cpu"
    }
