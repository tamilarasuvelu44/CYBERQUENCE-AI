"""Smoke-test the locally downloaded URLBERT Tiny v4 checkpoint."""

from pathlib import Path

MODEL_PATH = Path(__file__).parent / "models" / "urlbert_tiny_v4"
TEST_URLS = [
    "https://www.google.com",
    "https://github.com",
    "https://www.microsoft.com",
    "https://accounts-google-security.example.invalid/login",
    "https://microsoft-verify-account.example.invalid/secure",
]
PHISH_LABELS = {"label_1", "fish", "phish", "phishing"}
GOOD_LABELS = {"label_0", "good", "legitimate", "benign"}


def main():
    from transformers import AutoModelForSequenceClassification, AutoTokenizer, pipeline

    if not MODEL_PATH.is_dir():
        raise FileNotFoundError(
            f"Model not found at {MODEL_PATH}. Download it with the command in "
            "README_ML_GCP_INTEGRATION.md."
        )

    print("Loading URLBERT Tiny v4...")
    tokenizer = AutoTokenizer.from_pretrained(
        MODEL_PATH, local_files_only=True
    )
    model = AutoModelForSequenceClassification.from_pretrained(
        MODEL_PATH, local_files_only=True
    )
    labels = {label.casefold() for label in model.config.id2label.values()}
    if not labels.intersection(PHISH_LABELS) or not labels.intersection(GOOD_LABELS):
        raise ValueError(f"Unrecognized model labels: {model.config.id2label}")

    detector = pipeline(
        "text-classification",
        model=model,
        tokenizer=tokenizer,
        device=-1,
        top_k=None,
    )
    print("\n========== URL DETECTION RESULTS ==========")
    for url in TEST_URLS:
        predictions = detector(url, top_k=None)
        if predictions and isinstance(predictions[0], list):
            predictions = predictions[0]
        best = max(predictions, key=lambda prediction: prediction["score"])
        label = best["label"].casefold()
        if label in PHISH_LABELS:
            verdict = "PHISHING"
        elif label in GOOD_LABELS:
            verdict = "LEGITIMATE"
        else:
            raise ValueError(f"Unrecognized prediction label: {best['label']}")
        print(f"\nURL: {url}")
        print(f"Prediction: {verdict}")
        print(f"Confidence: {best['score']:.2%}")
    print("\nURLBERT TEST COMPLETED")


if __name__ == "__main__":
    main()
