"""Train the dedicated raw-URL classifier.

Dataset: ml/data/urls.csv
Required columns: url,label. Recommended optional column: domain_group.
URLs are parsed as strings only; this trainer never visits or resolves submitted URLs.
"""

from pathlib import Path
from urllib.parse import urlsplit

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline

from app.modules.multiscan.ml import URL_MODEL_PATH, normalize_url_for_ml
from app.modules.multiscan.url_features import registrable_domain
from ml.common import fit_save, grouped_holdout, read_binary_dataset

DATA = Path(__file__).parent / "data" / "urls.csv"


def _domain_group(url: str) -> str:
    value = url.strip()
    if "://" not in value:
        value = "http://" + value
    try:
        host = (urlsplit(value).hostname or "").lower().strip(".")
    except ValueError:
        host = ""
    if not host:
        raise ValueError(f"Could not derive a domain group from URL: {url[:100]}")
    # Uses the project's existing offline eTLD+1 heuristic. For highest-quality
    # grouping, provide the correct domain_group column from your dataset.
    return registrable_domain(host)


def build_pipeline():
    return make_pipeline(
        TfidfVectorizer(
            analyzer="char",
            ngram_range=(3, 6),
            min_df=2,
            max_features=50000,
            sublinear_tf=True,
        ),
        LogisticRegression(C=2.0, class_weight="balanced", max_iter=1200),
    )


def main():
    df = read_binary_dataset(DATA, "url", "domain_group")
    if "domain_group" not in df.columns:
        print("WARNING: domain_group missing; deriving a simple host grouping.")
        df["domain_group"] = df["url"].map(_domain_group)
    else:
        df["domain_group"] = df["domain_group"].astype(str).str.strip()
        if (df["domain_group"] == "").any():
            raise ValueError("domain_group cannot contain blank values.")

    X = df["url"].map(normalize_url_for_ml)
    y = df["label"]
    train_idx, test_idx, strategy = grouped_holdout(df, "domain_group")
    return fit_save(
        build_pipeline(),
        X,
        y,
        df,
        train_idx,
        test_idx,
        URL_MODEL_PATH,
        "url_char_tfidf_logistic_regression",
        DATA,
        strategy,
        [
            "Offline lexical model only: no DNS, WHOIS, certificate, page-content or reputation lookup."
        ],
    )


if __name__ == "__main__":
    main()
