"""Shared validation, grouped splitting and evaluation helpers for local ML training."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd
import sklearn
from sklearn.metrics import (
    accuracy_score,
    brier_score_loss,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import GroupShuffleSplit, train_test_split


def read_binary_dataset(
    path: Path, text_column: str, group_column: str | None = None
) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(
            f"Dataset not found: {path}\n"
            "Create it using the template and verified, correctly labelled examples."
        )
    df = pd.read_csv(path)
    required = {text_column, "label"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(
            f"{path.name} is missing columns: {', '.join(sorted(missing))}"
        )

    keep = [text_column, "label"] + (
        [group_column] if group_column and group_column in df.columns else []
    )
    df = df[keep].dropna(subset=[text_column, "label"]).copy()
    df[text_column] = df[text_column].astype(str).str.strip()
    df = df[df[text_column] != ""]
    df["label"] = pd.to_numeric(df["label"], errors="coerce")
    df = df.dropna(subset=["label"])
    df["label"] = df["label"].astype(int)

    if not set(df["label"].unique()).issubset({0, 1}):
        raise ValueError("Labels must be binary: 0=legitimate, 1=phishing/suspicious.")
    if df["label"].nunique() != 2:
        raise ValueError("Dataset must contain both label 0 and label 1.")
    counts = df["label"].value_counts()
    if int(counts.min()) < 10:
        raise ValueError(
            f"Need at least 10 rows per class for a smoke-test model; found {counts.to_dict()}."
        )
    df = df.drop_duplicates(subset=[text_column]).reset_index(drop=True)
    return df


def grouped_holdout(
    df: pd.DataFrame,
    group_column: str | None,
    label_column: str = "label",
    test_size: float = 0.20,
) -> tuple[np.ndarray, np.ndarray, str]:
    """Create a test set with no group overlap; fail rather than silently leak groups."""
    y = df[label_column].to_numpy()
    if group_column and group_column in df.columns:
        groups = df[group_column].fillna("").astype(str).str.strip().to_numpy()
        if any(not group for group in groups):
            raise ValueError(
                f"{group_column} contains blank values. Assign every row to a "
                "website, domain, campaign or source group before training."
            )

        unique_groups = set(groups)
        if len(unique_groups) < 4:
            raise ValueError(
                f"Only {len(unique_groups)} unique {group_column} groups were found. "
                "At least four independent groups are required for a grouped holdout; "
                "add more independent sources rather than falling back to a row-level split."
            )

        for seed in range(42, 242):
            splitter = GroupShuffleSplit(
                n_splits=1, test_size=test_size, random_state=seed
            )
            train_idx, test_idx = next(splitter.split(df, y, groups))
            if len(set(y[train_idx])) == 2 and len(set(y[test_idx])) == 2:
                if set(groups[train_idx]).isdisjoint(set(groups[test_idx])):
                    return train_idx, test_idx, f"GroupShuffleSplit({group_column})"

        raise ValueError(
            f"Could not create a grouped holdout with both labels in train and test. "
            f"Add more independent {group_column} groups for each class."
        )

    # Explicit fallback only when no grouping column was supplied. The metadata records this choice.
    train_idx, test_idx = train_test_split(
        np.arange(len(df)), test_size=test_size, random_state=42, stratify=y
    )
    return train_idx, test_idx, "stratified random split (no grouping column supplied)"


def positive_probabilities(model, X) -> np.ndarray:
    probs = model.predict_proba(X)
    classes = list(model.classes_)
    if 1 not in classes:
        raise ValueError("Trained classifier does not contain positive class 1.")
    return probs[:, classes.index(1)]


def evaluate_model(model, X_test, y_test) -> dict:
    probs = positive_probabilities(model, X_test)
    preds = (probs >= 0.5).astype(int)
    auc = roc_auc_score(y_test, probs) if len(set(y_test)) == 2 else None
    return {
        "accuracy": round(float(accuracy_score(y_test, preds)), 4),
        "precision": round(float(precision_score(y_test, preds, zero_division=0)), 4),
        "recall": round(float(recall_score(y_test, preds, zero_division=0)), 4),
        "f1": round(float(f1_score(y_test, preds, zero_division=0)), 4),
        "roc_auc": round(float(auc), 4) if auc is not None else None,
        "brier_score": round(float(brier_score_loss(y_test, probs)), 4),
        "confusion_matrix": confusion_matrix(y_test, preds, labels=[0, 1]).tolist(),
        "classification_report": classification_report(
            y_test,
            preds,
            labels=[0, 1],
            target_names=["legitimate", "phishing"],
            zero_division=0,
            output_dict=True,
        ),
    }


def fit_save(
    model,
    X,
    y,
    df: pd.DataFrame,
    train_idx,
    test_idx,
    model_path: Path,
    model_name: str,
    dataset_path: Path,
    split_strategy: str,
    limitations: list[str] | None = None,
) -> dict:
    X_train, X_test = X.iloc[train_idx], X.iloc[test_idx]
    y_train, y_test = y.iloc[train_idx], y.iloc[test_idx]
    model.fit(X_train, y_train)
    metrics = evaluate_model(model, X_test, y_test)

    model_path.parent.mkdir(parents=True, exist_ok=True)
    import joblib

    joblib.dump(model, model_path)

    metadata = {
        "model": model_name,
        "dataset": dataset_path.name,
        "dataset_source": "user-provided local labelled data",
        "trained_at_utc": datetime.now(UTC).isoformat(),
        "rows_after_deduplication": len(df),
        "train_rows": len(train_idx),
        "test_rows": len(test_idx),
        "class_counts": {
            str(int(k)): int(v) for k, v in df["label"].value_counts().to_dict().items()
        },
        "split_strategy": split_strategy,
        "threshold": 0.5,
        "scikit_learn": sklearn.__version__,
        "metrics": metrics,
        "limitations": limitations or [],
    }
    meta_path = model_path.with_name(model_path.stem + ".meta.json")
    meta_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    print(f"\n{model_name} saved: {model_path}")
    print(json.dumps(metadata, indent=2))
    return metadata
