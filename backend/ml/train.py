"""Train the TF-IDF + logistic regression text classifier on the synthetic set.
Run from the backend folder:  python -m ml.train"""

import json
from pathlib import Path

import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline

from app.modules.multiscan.ml import MODEL_PATH, normalize_for_ml

DATA = Path(__file__).parent / "data" / "synthetic_messages.csv"


def build_pipeline():
    return make_pipeline(
        TfidfVectorizer(
            ngram_range=(1, 2), min_df=2, sublinear_tf=True, max_features=20000
        ),
        LogisticRegression(C=2.0, class_weight="balanced", max_iter=1000),
    )


def main():
    df = pd.read_csv(DATA)
    X = [normalize_for_ml(t) for t in df["text"]]
    model = build_pipeline().fit(X, df["label"])
    MODEL_PATH.parent.mkdir(exist_ok=True)
    joblib.dump(model, MODEL_PATH)
    meta = {
        "rows": len(df),
        "campaigns": int(df["campaign"].nunique()),
        "data": "synthetic",
        "note": "trained on all campaigns; see ml/evaluate.py for held-out-campaign results",
    }
    (MODEL_PATH.parent / "text_clf.meta.json").write_text(json.dumps(meta, indent=2))
    print(f"Saved model to {MODEL_PATH} ({len(df)} rows)")


if __name__ == "__main__":
    main()
