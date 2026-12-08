"""EVIDENCE ENGINE: turns an analysis into a report that separates OBSERVED FACTS, SENDER CLAIMS, INFERENCES and ASSUMPTIONS,
and shows confidence, uncertainty and missing evidence. Nothing here is invented: every item comes from the analysis result."""

import html
from datetime import datetime

LABEL_TEXT = {
    "high_risk": "High risk",
    "suspicious": "Suspicious",
    "low_risk": "Low risk (not proof of safety)",
    "unable_to_determine": "Unable to determine",
}
MEANING = {
    "high_risk": "Several strong warning signs were observed together. Treat the content as a likely scam until you verify it independently.",
    "suspicious": "Some warning signs were observed. Verify through an official channel before acting.",
    "low_risk": "No strong warning signs were found in what was submitted. That does not prove the content is genuine or safe.",
    "unable_to_determine": "The tool could not reach a reliable verdict. Do not treat this as safe; verify through an official channel.",
}


def build_report(
    analysis_id: str,
    created_at: datetime | str,
    result: dict,
    chain: dict | None = None,
) -> dict:
    inds = result["indicators"]
    findings = []
    for i in inds:
        findings.append(
            {
                "type": "fact",
                "statement": i["description"],
                "evidence": i["evidence"],
                "strength": "strong" if i["strong"] else "weak",
                "ref": i["id"],
            }
        )
    for r in (result.get("identity") or {}).get("relationships", []):
        findings.append(
            {
                "type": "claim",
                "statement": f"The content presents itself as {r['org']}, using {r['contact_type']} {r['contact']}.",
                "evidence": r["provenance"].get("org_snippet", ""),
                "strength": r["status"],
                "ref": r["status"],
            }
        )
    for t in result.get("inferences", []):
        findings.append(
            {
                "type": "inference",
                "statement": t,
                "evidence": "Derived from the strong indicators above.",
                "strength": "",
                "ref": "",
            }
        )
    assumptions = [
        "The submitted content is complete and has not been edited.",
        "No contact detail in the content was independently verified. All sender claims are treated as unverified.",
    ]
    src = (result.get("source") or {}).get("type", "")
    if "image" in src.lower() or "Screenshot" in src:
        assumptions.append("Text read from the image by OCR is accurate.")
    if "Audio" in src:
        assumptions.append("The speech-to-text transcript is accurate.")
    kind_notes = []
    if result["scores"]["ml"] is None and result["kind"] in (
        "text",
        "email",
        "image",
        "pdf",
        "audio",
    ):
        kind_notes.append("The ML model was not used for this result (rules only).")
    uncertainty = {
        "label": result["label"],
        "confidence": result["confidence"],
        "confidence_basis": "Qualitative. Not a calibrated probability: no validation on real-world scam data has been done.",
        "signals": f"Rule score {result['scores']['rules']}"
        + (
            f", ML score {result['scores']['ml']}"
            if result["scores"]["ml"] is not None
            else ""
        ),
        "notes": result.get("notes", []) + kind_notes,
    }
    rep = {
        "analysis_id": analysis_id,
        "kind": result["kind"],
        "created_at": str(created_at),
        "verdict": {
            "label": result["label"],
            "label_text": LABEL_TEXT[result["label"]],
            "risk_score": result["risk_score"],
            "summary": result["summary"],
            "what_it_means": MEANING[result["label"]],
        },
        "findings": findings,
        "assumptions": assumptions,
        "uncertainty": uncertainty,
        "missing_evidence": result["missing_evidence"],
        "limitations": result["limitations"],
        "identity": result.get("identity", {"relationships": []}),
        "consequence": result.get("consequence"),
        "safety": result.get("safety"),
        "chain": chain,
        "engine": result["model_version"],
    }
    rep["executive_summary"] = executive_summary(rep)
    rep["markdown"] = to_markdown(rep)
    return rep


def executive_summary(r: dict) -> str:
    v = r["verdict"]
    parts = [f"Result: {v['label_text']}. {v['summary']}"]
    c = r.get("consequence")
    if c and c["dimensions"]:
        top = max(
            c["dimensions"],
            key=lambda d: ["none", "low", "moderate", "high", "severe"].index(
                d["severity"]
            ),
        )
        parts.append(
            f"Highest concern: {top['label'].lower()} (severity {top['severity']}, likelihood {top['likelihood']})."
        )
    s = r.get("safety")
    if s and s["actions"]:
        parts.append("First step: " + s["actions"][0]["text"])
    if r.get("chain"):
        parts.append(
            f"This scan is linked to {len(r['chain']['event_ids']) - 1} other scan(s) ({r['chain']['status'].replace('_', ' ')})."
        )
    return " ".join(parts)


def _md(s: str) -> str:
    return str(s).replace("\n", " ")


def to_markdown(r: dict) -> str:
    v, L = r["verdict"], []
    L += [
        "# CYBERQUENCE AI report",
        f"*Generated for analysis {r['analysis_id']} on {r['created_at']}. Engine: {r['engine']}*",
        "",
        "## Executive summary",
        r.get("executive_summary", ""),
        "",
        f"## Result: {v['label_text']}"
        + (f" (score {v['risk_score']})" if v["risk_score"] is not None else ""),
        v["summary"],
        "",
        f"**What this means:** {v['what_it_means']}",
        "",
    ]
    for title, typ in (
        ("Observed facts", "fact"),
        ("Claims made by the sender (unverified)", "claim"),
        ("Inferences (interpretation, not fact)", "inference"),
    ):
        items = [f for f in r["findings"] if f["type"] == typ]
        if items:
            L.append(f"## {title}")
            for f in items:
                L.append(
                    f"- {_md(f['statement'])}"
                    + (
                        f"  \n  Evidence: `{_md(f['evidence'])}`"
                        if f["evidence"]
                        else ""
                    )
                )
            L.append("")
    L += ["## Assumptions"] + [f"- {a}" for a in r["assumptions"]] + [""]
    u = r["uncertainty"]
    L += (
        [
            "## Confidence and uncertainty",
            f"- Confidence: **{u['confidence']}**. {u['confidence_basis']}",
            f"- Signals: {u['signals']}",
        ]
        + [f"- {n}" for n in u["notes"]]
        + [""]
    )
    L += ["## What is missing"] + [f"- {m}" for m in r["missing_evidence"]] + [""]
    if r["identity"]["relationships"]:
        L.append("## Identity checks")
        for x in r["identity"]["relationships"]:
            L.append(
                f"- {x['org']} ↔ {x['contact_type']} {x['contact']}: **{x['status'].replace('_', ' ')}**. {x['basis']}"
            )
        L.append("")
    c = r.get("consequence")
    if c:
        L.append("## Possible consequences")
        L.append(
            f"Overall severity: **{c['overall']['severity']}**, likelihood: **{c['overall']['likelihood'].replace('_', ' ')}**."
        )
        for d in c["dimensions"]:
            L.append(
                f"- **{d['label']}**: severity {d['severity']}, likelihood {d['likelihood']}. {d['what_could_happen']}"
            )
        L += [f"*{c['disclaimer']}*", ""]
    if r.get("chain"):
        ch = r["chain"]
        L += [
            "## Connected events (ThreatChain)",
            f"Status: **{ch['status'].replace('_', ' ')}**. Individual score {ch['individual_max_score']}, connected score {ch['connected_score']}.",
        ]
        for l in ch["links"]:
            L += [f"- ({l['strength']}) {x}" for x in l["reasons"]]
        L += [f"*{ch['caveat']}*", ""]
    s = r.get("safety")
    if s:
        L.append("## Recommended next steps")
        L += [
            f"{n}. [{a['urgency']}] {a['text']}" for n, a in enumerate(s["actions"], 1)
        ]
        if s["if_already_acted"]:
            L += ["", "### If you have already acted"] + [
                f"- **{x['if']}:** {x['do']}" for x in s["if_already_acted"]
            ]
        if s["reporting"]:
            L += ["", "### Where to report (India)"] + [
                f"- **{x['name']}**: {x['when']}. {x['how']}" for x in s["reporting"]
            ]
        L += ["", f"*{s['never_automatic']}*", ""]
    L += ["## Limitations"] + [f"- {x}" for x in r["limitations"]]
    return "\n".join(L)


def to_html(r: dict) -> str:
    """Self-contained, printable page (use the browser's Print → Save as PDF). Every value is HTML-escaped."""
    e = html.escape
    body = []
    for line in r["markdown"].split("\n"):
        t = e(line)
        if line.startswith("# "):
            body.append(f"<h1>{t[2:]}</h1>")
        elif line.startswith("### "):
            body.append(f"<h3>{t[4:]}</h3>")
        elif line.startswith("## "):
            body.append(f"<h2>{t[3:]}</h2>")
        elif line.startswith("- "):
            body.append(f"<li>{t[2:]}</li>")
        elif line.strip():
            body.append(f"<p>{t}</p>")
    css = "body{font:15px/1.5 system-ui,Segoe UI,sans-serif;max-width:800px;margin:2rem auto;padding:0 1rem;color:#111}h1,h2{border-bottom:1px solid #ddd}li{margin:.25rem 0}code{background:#f3f3f3}"
    return f"<!doctype html><html lang='en'><head><meta charset='utf-8'><title>CYBERQUENCE AI report</title><style>{css}</style></head><body>{''.join(body)}</body></html>"
