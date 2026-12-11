"""Combine rules, URL features and the optional ML model into one explainable result.
Design rules (from the project brief):
  * urgency, unfamiliarity or an ML score alone can never produce 'high_risk';
  * every claim points to observed evidence; nothing is 'verified' because no lookups are made;
  * 'unable_to_determine' is a real outcome."""
import logging
logger = logging.getLogger("cyberquence.multiscan")
from ...integrations import public_url_cache_key, upstash
from . import ml
from .email_parser import header_indicators, parse_email
from .indicators import Indicator, noisy_or
from .rules import find_urls, run_rules
from .url_features import is_official_domain, url_indicators

HIGH, SUSPICIOUS = 0.55, 0.30
DISAGREE = 0.50
RULES_VERSION = "rules-1.0"

LIMITATIONS = [
    "This is a decision-support tool, not proof. Both rules and the model can be wrong.",
    "No external threat-intelligence lookup, WHOIS check or website visit was performed.",
    "English only at present.",
]
INFERENCE = {
    "credential": "Requests like this are commonly used to take over accounts or payments. Whether the sender is genuine was NOT verified.",
    "payment": "Upfront-fee and urgent-payment requests are a common pattern in advance-fee and payment fraud.",
    "reward": "Unexpected prize claims that ask for action are a common scam pattern.",
    "secrecy": "Asking you to keep a request secret is a common manipulation tactic.",
    "remote_access": "Remote-access tools give a caller control of your device; legitimate organisations rarely ask for this unprompted.",
    "url_deception": "The link or sender details appear designed to look like something they are not.",
    "investment": "Guaranteed or doubling returns are a common investment-scam claim.",
    "healthcare": "Healthcare context plus an urgent payment request. Verify with the provider using an official number.",
    "impersonation": "The message may be impersonating someone you know or an organisation.",
    "attachment": "Attachment types like this are commonly used to deliver malware. The file was not opened.",
}


def non_latin_share(text: str) -> tuple[float, str]:
    """Share of letters that are not Latin, and the dominant script name. Rules and model are English-only."""
    counts = {"Tamil": 0, "Devanagari": 0, "other non-Latin": 0}
    letters = 0
    for ch in text:
        if not ch.isalpha():
            continue
        letters += 1
        o = ord(ch)
        if 0x0B80 <= o <= 0x0BFF:
            counts["Tamil"] += 1
        elif 0x0900 <= o <= 0x097F:
            counts["Devanagari"] += 1
        elif o > 0x024F:
            counts["other non-Latin"] += 1
    if not letters:
        return 0.0, ""
    name, n = max(counts.items(), key=lambda kv: kv[1])
    return sum(counts.values()) / letters, name


def combine_scores(rule_score: float, ml_prob: float | None) -> float:
    return rule_score if ml_prob is None else round(0.5 * rule_score + 0.5 * ml_prob, 4)


def _dedupe(inds: list[Indicator]) -> list[Indicator]:
    seen, out = set(), []
    for i in inds:
        key = (i.id, i.evidence)
        if key not in seen:
            seen.add(key)
            out.append(i)
    return out


def _unable(kind: str, reason: str, extra_missing: list[str] | None = None) -> dict:
    return {
        "kind": kind,
        "label": "unable_to_determine",
        "risk_score": None,
        "confidence": "low",
        "summary": f"Unable to determine: {reason}",
        "scores": {"rules": None, "ml": None},
        "indicators": [],
        "inferences": [],
        "missing_evidence": extra_missing or [reason],
        "limitations": LIMITATIONS,
        "notes": [],
        "urls": [],
        "model_version": _version(),
    }


def _version() -> str:
    return f"{RULES_VERSION} + {ml.model_version()}"


def _finalize(
    kind: str,
    inds: list[Indicator],
    ml_prob: float | None,
    missing: list[str],
    urls: list[dict],
    allow_ml_note: bool = True,
) -> dict:
    inds = _dedupe(inds)
    rule_score = noisy_or([i.weight for i in inds])
    combined = combine_scores(rule_score, ml_prob)
    strong = [i for i in inds if i.strong]
    notes: list[str] = []

    if ml_prob is not None and abs(rule_score - ml_prob) > DISAGREE:
        label, confidence = "unable_to_determine", "low"
        notes.append(
            f"Rule score ({rule_score:.2f}) and model score ({ml_prob:.2f}) disagree strongly, so no verdict is given."
        )
        summary = "Unable to determine: the independent signals disagree. Treat with caution and verify through an official channel."
    else:
        if combined >= SUSPICIOUS and not strong:
            if combined > 0.49:
                notes.append(
                    "Score capped: there is no strong indicator (only urgency, links or a model score), and those alone are not enough to call something high-risk."
                )
            combined = min(combined, 0.49)
        label = (
            "high_risk"
            if combined >= HIGH
            else "suspicious"
            if combined >= SUSPICIOUS
            else "low_risk"
        )
        cats = {i.category for i in inds if i.category != "context"}
        if label == "high_risk":
            confidence = (
                "high"
                if (
                    len(strong) >= 2
                    or (ml_prob is not None and ml_prob >= 0.5 and len(cats) >= 2)
                )
                else "medium"
            )
        elif label == "suspicious":
            confidence = "medium" if ml_prob is not None else "low"
        else:
            confidence = (
                "medium" if (ml_prob is not None and ml_prob < SUSPICIOUS) else "low"
            )
        top = sorted(inds, key=lambda i: -i.weight)[:3]
        if label == "low_risk":
            summary = "No strong warning signs were found in what was submitted. This does not prove it is safe."
        else:
            prefix = (
                "Several strong warning signs"
                if label == "high_risk"
                else "Some warning signs"
            )
            summary = (
                f"{prefix} found: "
                + "; ".join(i.description.split(" (")[0] for i in top)
                + "."
            )

    inferences = [
        INFERENCE[c]
        for c in dict.fromkeys(i.category for i in strong)
        if c in INFERENCE
    ]
    if ml_prob is None and kind in ("text", "email"):
        missing = missing + [
            "The ML model is not loaded (run `python -m ml.train`), so only rule-based analysis was used."
        ]
    missing = (
        missing
        + (["Link destinations were not visited or looked up."] if urls else [])
        + [
            "The sender's identity was not verified. Contact the organisation through an official channel."
        ]
    )
    return {
        "kind": kind,
        "label": label,
        "risk_score": None if label == "unable_to_determine" else round(combined, 3),
        "confidence": confidence,
        "confidence_note": "Qualitative estimate, not a calibrated probability.",
        "summary": summary,
        "scores": {
            "rules": rule_score,
            "ml": None if ml_prob is None else round(ml_prob, 4),
        },
        "indicators": [i.to_dict() for i in sorted(inds, key=lambda i: -i.weight)],
        "inferences": inferences,
        "missing_evidence": missing,
        "limitations": LIMITATIONS,
        "notes": notes,
        "urls": urls,
        "model_version": _version(),
    }


def _urls_to_indicators(urls: list[str]) -> tuple[list[Indicator], list[dict]]:
    inds, feats = [], []
    for u in urls:
        ui, f = url_indicators(u)
        inds += ui
        if f:
            feats.append(
                {
                    k: f[k]
                    for k in (
                        "url",
                        "host",
                        "registrable_domain",
                        "tld",
                        "is_shortener",
                        "uses_https",
                    )
                }
            )
    return inds, feats


def analyze_text(
    text: str,
    ml_predictor=None,
    *,
    kind: str = "text",
    extra_indicators: list[Indicator] | None = None,
    extra_urls: list[str] | None = None,
    extra_missing: list[str] | None = None,
) -> dict:
    """Analyse text. The extra_* arguments let Phase 3 fuse evidence from files (OCR, PDF, audio) into the same result."""
    text = (text or "").strip()[:20_000]
    if len(text) < 10 and not extra_indicators and not extra_urls:
        return _unable(
            kind,
            "the text is too short to analyse.",
            (extra_missing or []) + ["No readable text was found."],
        )
    predictor = ml_predictor or ml.predict_proba
    inds = run_rules(text) + list(extra_indicators or [])
    url_inds, feats = _urls_to_indicators(
        list(dict.fromkeys(find_urls(text) + list(extra_urls or [])))[:8]
    )
    ml_prob = predictor(text) if len(text) >= 10 else None
    share, script = non_latin_share(text)
    missing = list(extra_missing or [])
    if share >= 0.3:
        missing.append(
            f"About {share:.0%} of the letters are {script} script. The rules and model are English-only, so this analysis is unreliable for the non-English part."
        )
    res = _finalize(kind, inds + url_inds, ml_prob, missing, feats)
    if (
        share >= 0.5 and res["label"] == "low_risk"
    ):  # never reassure about text we cannot read
        res.update(
            label="unable_to_determine",
            risk_score=None,
            confidence="low",
            summary=f"Unable to determine: most of the text is in {script} script, which this version cannot analyse reliably.",
        )
        res["notes"] = res["notes"] + [
            "A 'low risk' result was replaced because the language is not supported yet."
        ]
    return res


def analyze_url(url: str) -> dict:
    url = (url or "").strip()[:2048]

    inds, f = url_indicators(url)

    if f is None:
        return _unable("url", "this does not look like a valid URL.")

    cache_key = public_url_cache_key(url)
    if cache_key:
        cached = upstash.get(cache_key)
        if isinstance(cached, dict):
            return cached

    missing = []

    # Existing TF-IDF + Logistic Regression model
    legacy_ml_prob = ml.predict_url_proba(url)

    if legacy_ml_prob is None:
        missing.append(
            "The existing URL TF-IDF model is not loaded."
        )

    # New pretrained URLBERT model
    urlbert_result = None
    urlbert_prob = None

    try:
        from .urlbert_detector import predict_url as predict_urlbert

        urlbert_result = predict_urlbert(url)
        urlbert_prob = float(
            urlbert_result["scores"]["phishing"]
        )

    except Exception:
        logger.exception("URLBERT prediction failed")

        missing.append(
            "The pretrained URLBERT model was unavailable; "
            "its prediction was excluded."
        )

    # Combine available model predictions.
    available_scores = [
        score
        for score in (legacy_ml_prob, urlbert_prob)
        if score is not None
    ]

    ensemble_prob = (
        sum(available_scores) / len(available_scores)
        if available_scores
        else None
    )

    if ensemble_prob is None:
        missing.append(
            "No URL machine-learning model was available; "
            "only offline URL rules were used."
        )

    features = [
        {
            k: f[k]
            for k in (
                "url",
                "host",
                "registrable_domain",
                "tld",
                "is_shortener",
                "uses_https",
            )
        }
    ]

    # Preserve the existing rules and risk-scoring engine.
    res = _finalize(
        "url",
        inds,
        ensemble_prob,
        missing,
        features,
    )

    # A known official domain must not be promoted to a threat verdict solely
    # because a statistical model disagrees with the offline allowlist.
    if not inds and is_official_domain(f["registrable_domain"]):
        res.update(
            label="low_risk",
            risk_score=0.0,
            confidence="low",
            summary="No strong warning signs were found on this locally recognized official-domain pattern. This does not prove the page or domain is genuine.",
            notes=[],
        )

    # Expose individual model results for explainability.
    res["url_models"] = {
        "url_tfidf_lr": {
            "available": legacy_ml_prob is not None,
            "phishing_score": (
                round(legacy_ml_prob, 4)
                if legacy_ml_prob is not None
                else None
            ),
        },
        "urlbert_tiny_v4": {
            "available": urlbert_result is not None,
            "prediction": urlbert_result,
        },
        "ensemble": {
            "models_used": len(available_scores),
            "phishing_score": (
                round(ensemble_prob, 4)
                if ensemble_prob is not None
                else None
            ),
        },
    }

    if urlbert_result is not None:
        res["model_version"] += " + URLBERT-Tiny-v4"

    res["missing_evidence"] = [
        m for m in res["missing_evidence"]
        if "message ML model" not in m
    ]

    res["missing_evidence"].append(
        "Offline analysis only: the page content, certificate "
        "and domain age were not checked."
    )

    if cache_key:
        upstash.setex(cache_key, 300, res)

    return res



def analyze_email(
    raw: str, ml_predictor=None, extra_indicators: list[Indicator] | None = None
) -> dict:
    raw = (raw or "")[:200_000]
    if len(raw.strip()) < 20:
        return _unable("email", "the email content is too short to analyse.")
    p = parse_email(raw)
    h_inds, missing = header_indicators(p)
    body = p["body"]
    inds = h_inds + run_rules(body + " " + p["subject"]) + list(extra_indicators or [])
    urls = find_urls(body) + [
        h for h, _ in p["links"] if h.lower().startswith(("http", "www"))
    ]
    url_inds, feats = _urls_to_indicators(list(dict.fromkeys(urls))[:8])
    predictor = ml_predictor or ml.predict_proba
    ml_prob = predictor(p["subject"] + ". " + body) if len(body) >= 10 else None
    res = _finalize("email", inds + url_inds, ml_prob, missing, feats)
    res["email_meta"] = {
        "subject": p["subject"],
        "from": p["from_addr"],
        "attachments": [a["filename"] for a in p["attachments"]],
    }
    return res
