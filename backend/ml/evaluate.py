"""Evaluate rules-only vs ML-only vs hybrid with campaign-grouped cross-validation.
Every message is scored by a model that never saw ANY message from the same campaign.
Run from the backend folder:  python -m ml.evaluate"""

import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import (
    brier_score_loss,
    precision_recall_fscore_support,
    roc_auc_score,
)
from sklearn.model_selection import GroupKFold

from app.modules.multiscan.analyzer import analyze_text
from app.modules.multiscan.ml import normalize_for_ml
from ml.train import DATA, build_pipeline

RESULTS = Path(__file__).parent / "results"


def metrics(y, pred, score, name, abstain=0.0):
    y, pred = np.array(y), np.array(pred)
    p, r, f1, _ = precision_recall_fscore_support(
        y, pred, average="binary", zero_division=0
    )
    fp = int(((pred == 1) & (y == 0)).sum())
    fn = int(((pred == 0) & (y == 1)).sum())
    return {
        "method": name,
        "precision": round(p, 3),
        "recall": round(r, 3),
        "f1": round(f1, 3),
        "false_positive_rate": round(fp / max(1, (y == 0).sum()), 3),
        "false_negative_rate": round(fn / max(1, (y == 1).sum()), 3),
        "auc": round(roc_auc_score(y, score), 3),
        "brier": round(brier_score_loss(y, np.clip(score, 0, 1)), 3),
        "abstain_rate": round(abstain, 3),
    }


def main():
    df = pd.read_csv(DATA)
    X = [normalize_for_ml(t) for t in df["text"]]
    y = df["label"].values
    oof = np.zeros(len(df))
    for tr, te in GroupKFold(n_splits=5).split(X, y, groups=df["campaign"]):
        m = build_pipeline().fit([X[i] for i in tr], y[tr])
        oof[te] = m.predict_proba([X[i] for i in te])[:, 1]
    lookup = dict(zip(df["text"], oof))

    rows, lat = {}, []
    rules = [analyze_text(t, ml_predictor=lambda _t: None) for t in df["text"]]
    rows["rules_only"] = metrics(
        y,
        [r["risk_score"] is not None and r["risk_score"] >= 0.30 for r in rules],
        [r["scores"]["rules"] for r in rules],
        "Rules only (score >= 0.30)",
    )
    rows["ml_only"] = metrics(y, oof >= 0.5, oof, "ML only (prob >= 0.5)")
    hyb = []
    for t in df["text"]:
        s = time.perf_counter()
        hyb.append(analyze_text(t, ml_predictor=lambda _t, t=t: float(lookup[t])))
        lat.append((time.perf_counter() - s) * 1000)
    abst = np.mean([h["label"] == "unable_to_determine" for h in hyb])
    hscore = [(h["risk_score"] if h["risk_score"] is not None else 0.0) for h in hyb]
    rows["hybrid"] = metrics(
        y,
        [h["label"] in ("high_risk", "suspicious") for h in hyb],
        hscore,
        "Hybrid (rules+ML, gated; abstentions count as negative)",
        abst,
    )
    rows["latency_ms_mean_hybrid"] = round(float(np.mean(lat)), 2)
    rows["n"] = len(df)
    rows["split"] = "GroupKFold(5) by campaign"
    rows["data"] = (
        "SYNTHETIC template data - sanity check only, not real-world accuracy"
    )

    # per-campaign misses (to see which campaigns the system fails on)
    per = []
    for camp, g in df.groupby("campaign"):
        idx = g.index.values
        lab = int(g["label"].iloc[0])
        wrong = sum(
            (hyb[i]["label"] in ("high_risk", "suspicious")) != bool(lab) for i in idx
        )
        per.append(
            {"campaign": camp, "label": lab, "n": len(idx), "hybrid_errors": int(wrong)}
        )
    rows["per_campaign"] = per
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "text_eval.json").write_text(json.dumps(rows, indent=2))

    print(f"\n{'method':62s} prec  rec   F1   FPR   FNR   AUC  Brier")
    for k in ("rules_only", "ml_only", "hybrid"):
        r = rows[k]
        print(
            f"{r['method']:62s} {r['precision']:.2f}  {r['recall']:.2f}  {r['f1']:.2f}  {r['false_positive_rate']:.2f}  "
            f"{r['false_negative_rate']:.2f}  {r['auc']:.2f}  {r['brier']:.2f}"
        )
    print(
        f"\nHybrid abstain rate: {rows['hybrid']['abstain_rate']:.2%}   mean latency: {rows['latency_ms_mean_hybrid']} ms/message"
    )
    print(
        "Campaigns with hybrid errors:",
        [(p["campaign"], p["hybrid_errors"]) for p in per if p["hybrid_errors"]]
        or "none",
    )
    print("NOTE:", rows["data"])


if __name__ == "__main__":
    main()
