"""CONSEQUENCE AI: what could go wrong if the sender's instructions were followed.
Severity, likelihood, supporting evidence and uncertainty are reported SEPARATELY.
This is a transparent, rule-based heuristic. It does not predict actual losses and is not validated on real victims."""

LEVELS = ["none", "low", "moderate", "high", "severe"]
LIK = ["none_identified", "unclear", "possible", "likely"]

DIMS = {
    "financial": (
        "Financial loss",
        {
            "advance_fee",
            "payment_request",
            "untraceable_payment",
            "reward",
            "investment_bait",
            "health_payment",
            "emergency_claim",
            "new_number",
            "job_bait",
            "secrecy",
        },
    ),
    "identity": (
        "Identity theft",
        {"kyc", "credential_request", "identity_conflict", "email_display_name_brand"},
    ),
    "privacy": (
        "Privacy exposure",
        {
            "credential_request",
            "remote_access",
            "install_app",
            "kyc",
            "health_payment",
            "url_brand_mismatch",
            "url_lookalike",
            "pdf_embedded_files",
        },
    ),
    "account": (
        "Account compromise",
        {
            "credential_request",
            "remote_access",
            "install_app",
            "url_brand_mismatch",
            "url_lookalike",
            "url_ip_host",
            "url_punycode",
            "email_link_text_mismatch",
            "email_exec_attachment",
            "email_double_ext",
            "pdf_javascript",
            "docx_macros",
            "email_auth_fail",
        },
    ),
    "healthcare": ("Healthcare-communication fraud", {"health_payment"}),
}
COULD = {
    "financial": "You could lose money, often in small steps that grow, and payments by UPI or gift card are hard to reverse.",
    "identity": "Details such as KYC, PAN, Aadhaar or card data could be misused to open accounts or impersonate you.",
    "privacy": "Personal, financial or health information on your device or accounts could be exposed.",
    "account": "Someone could gain access to your bank, e-mail or payment accounts or take control of your device.",
    "healthcare": "A fake medical or insurance payment request could cost money and expose health or insurance details. This tool gives no medical advice.",
}
HEALTH_WORDS = (
    "hospital",
    "clinic",
    "surgery",
    "insurance",
    "medical",
    "patient",
    "health report",
    "treatment",
)


def _lvl(a: str, b: str) -> str:
    return LEVELS[max(LEVELS.index(a), LEVELS.index(b))]


def _severity(dim: str, ids: set[str], amounts: list[int]) -> str:
    top = max(amounts) if amounts else 0
    if dim == "financial":
        if top >= 100_000:
            return "severe"
        if top >= 10_000 or ids & {"investment_bait", "emergency_claim"}:
            return "high"
        return (
            "moderate"
            if ids & {"advance_fee", "payment_request", "untraceable_payment", "reward"}
            else "low"
        )
    if dim == "identity":
        return "high" if "kyc" in ids else "moderate"
    if dim == "privacy":
        return (
            "high"
            if "remote_access" in ids
            else "moderate"
            if ids & {"credential_request", "install_app", "kyc", "health_payment"}
            else "low"
        )
    if dim == "account":
        if ids & {
            "credential_request",
            "remote_access",
            "email_exec_attachment",
            "email_double_ext",
            "pdf_javascript",
            "docx_macros",
        }:
            return "high"
        return (
            "moderate"
            if ids
            & {
                "url_brand_mismatch",
                "url_lookalike",
                "url_ip_host",
                "url_punycode",
                "email_link_text_mismatch",
            }
            else "low"
        )
    return "high" if top >= 10_000 else "moderate"


def assess(
    result: dict, facts: dict | None = None, chain_has_hard_link: bool = False
) -> dict:
    facts = facts or {}
    label, inds = result["label"], result["indicators"]
    by_id: dict[str, list[dict]] = {}
    for i in inds:
        by_id.setdefault(i["id"], []).append(i)
    health = bool(facts.get("health_context"))
    dims = []
    for key, (title, members) in DIMS.items():
        ids = set(by_id) & members
        if key == "healthcare" and health:
            ids |= set(by_id) & DIMS["financial"][1] | (
                set(by_id) & {"credential_request", "kyc"}
            )
        if key == "healthcare" and not ids:
            continue
        if not ids:
            continue
        strong = sum(1 for i in ids for x in by_id[i] if x["strong"])
        if label == "unable_to_determine":
            lik = "unclear"
        elif strong >= 2 or (strong >= 1 and label == "high_risk"):
            lik = "likely"
        else:
            lik = "possible"
        if chain_has_hard_link and lik == "possible":
            lik = "likely"
        sev = _severity(key, ids, facts.get("amounts_inr", []))
        unc = ["Heuristic based only on the text you submitted."]
        if key == "financial":
            unc.append(
                "Amounts are only those written in the message; real loss depends on what you do and how your bank responds."
                if facts.get("amounts_inr")
                else "No amount was stated, so severity is a general level, not a figure."
            )
        if label == "unable_to_determine":
            unc.append(
                "The overall result was 'unable to determine', so likelihood is unclear."
            )
        if chain_has_hard_link:
            unc.append(
                "Likelihood was raised one step because this event shares an identifier with other flagged events."
            )
        dims.append(
            {
                "id": key,
                "label": title,
                "severity": sev,
                "likelihood": lik,
                "what_could_happen": COULD[key],
                "supporting": [
                    {
                        "id": i,
                        "description": x["description"],
                        "evidence": x["evidence"],
                        "strong": x["strong"],
                    }
                    for i in sorted(ids)
                    for x in by_id[i]
                ][:6],
                "uncertainty": unc,
            }
        )
    sev = "none"
    lik = "none_identified"
    for d in dims:
        sev = _lvl(sev, d["severity"])
        lik = LIK[max(LIK.index(lik), LIK.index(d["likelihood"]))]
    if label == "unable_to_determine" and not dims:
        lik = "unclear"
    return {
        "dimensions": dims,
        "overall": {"severity": sev, "likelihood": lik},
        "disclaimer": "Indicative assessment of possible consequences if the instructions were followed. It is not a prediction of actual loss "
        "and not legal, financial or medical advice.",
    }


def health_context(text: str) -> bool:
    t = text.lower()
    return any(w in t for w in HEALTH_WORDS)
