"""Train a screenshot-specific classifier from OCR text exported by prepare_screenshots.py.

This is an OCR-text classifier, not a vision model. It does not learn screenshot layout,
brand logos, colours or visual similarities.
"""

from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import FeatureUnion, make_pipeline

from app.modules.multiscan.ml import SCREENSHOT_MODEL_PATH, normalize_screenshot_text
from ml.common import fit_save, grouped_holdout, read_binary_dataset

DATA = Path(__file__).parent / "data" / "screenshots.csv"


def build_pipeline():
    features = FeatureUnion(
        [
            (
                "word",
                TfidfVectorizer(
                    analyzer="word",
                    ngram_range=(1, 2),
                    min_df=2,
                    max_features=12000,
                    sublinear_tf=True,
                ),
            ),
            (
                "char",
                TfidfVectorizer(
                    analyzer="char",
                    ngram_range=(3, 5),
                    min_df=2,
                    max_features=16000,
                    sublinear_tf=True,
                ),
            ),
        ]
    )
    return make_pipeline(
        features,
        LogisticRegression(C=1.5, class_weight="balanced", max_iter=1200),
    )


def main():
    df = read_binary_dataset(DATA, "text", "site_group")
    if "site_group" not in df.columns:
        raise ValueError(
            "screenshots.csv needs a site_group column so screenshots from the same site "
            "do not appear in both training and test sets."
        )
    df["site_group"] = df["site_group"].astype(str).str.strip()
    if (df["site_group"] == "").any():
        raise ValueError("site_group cannot contain blank values.")
    X = df["text"].map(normalize_screenshot_text)
    y = df["label"]
    train_idx, test_idx, strategy = grouped_holdout(df, "site_group")
    return fit_save(
        build_pipeline(),
        X,
        y,
        df,
        train_idx,
        test_idx,
        SCREENSHOT_MODEL_PATH,
        "screenshot_ocr_tfidf_logistic_regression",
        DATA,
        strategy,
        [
            "Uses OCR-extracted text only; no visual layout, logo, colour or image embedding model.",
            "OCR errors and language coverage affect model reliability.",
        ],
    )


if __name__ == "__main__":
    main()
