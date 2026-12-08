"""SAFETY ACTION ENGINE: practical next steps. It only RECOMMENDS. It never pays, blocks, messages or reports anyone for you.
Reporting channels (India) were checked against government sources on 2026-11-30; confirm on the official site before relying on them."""

REPORTING_IN = [
    {
        "name": "Chakshu (Sanchar Saathi, Dept. of Telecommunications)",
        "when": "Report a suspected fraud call, SMS or WhatsApp message",
        "how": "sancharsaathi.gov.in, then Citizen Centric Services, then Chakshu",
        "url": "https://sancharsaathi.gov.in",
    },
    {
        "name": "National Cybercrime Reporting Portal and helpline 1930",
        "when": "If you have already lost money or shared sensitive details",
        "how": "cybercrime.gov.in or call 1930 as soon as possible",
        "url": "https://cybercrime.gov.in",
    },
]


def _has(res: dict, *ids: str) -> bool:
    got = {i["id"] for i in res["indicators"]}
    return bool(got & set(ids))


def recommend(
    result: dict,
    consequence: dict,
    chain: dict | None = None,
    facts: dict | None = None,
) -> dict:
    facts = facts or {}
    label = result["label"]
    dims = {d["id"] for d in consequence["dimensions"]}
    actions: list[dict] = []

    def add(id_, text, why, urgency):
        actions.append({"id": id_, "text": text, "why": why, "urgency": urgency})

    if label == "low_risk" and not dims:
        add(
            "verify_if_unexpected",
            "No strong warning signs were found. If you were not expecting this, still confirm with the organisation through an official channel before acting.",
            "Low risk is not proof of safety.",
            "optional",
        )
        return {
            "actions": actions,
            "if_already_acted": [],
            "reporting": [],
            "never_automatic": _NEVER,
            "region": "IN",
        }

    if "financial" in dims or _has(
        result, "advance_fee", "payment_request", "untraceable_payment"
    ):
        add(
            "pause_payment",
            "Do not send any money or pay any 'fee' now. Genuine organisations do not ask for urgent payment through a message.",
            "Payment or fee request found.",
            "now",
        )
    if _has(result, "credential_request", "kyc", "remote_access"):
        add(
            "no_codes",
            "Never share OTPs, PINs, CVV, passwords, card numbers or PAN/Aadhaar details with anyone who contacted you first, including someone claiming to be your bank.",
            "The message asks for codes or identity details.",
            "now",
        )
    if _has(result, "remote_access", "install_app"):
        add(
            "no_install",
            "Do not install apps or remote-access software (such as AnyDesk or TeamViewer) because a message or caller asked you to.",
            "Asks you to install software.",
            "now",
        )
    if (
        result["kind"] == "url"
        or result.get("urls")
        or _has(result, "email_link_text_mismatch")
        or (result.get("source") or {}).get("qr_urls")
    ):
        add(
            "no_click",
            "Do not open the link or scan the QR code. If you must visit the organisation, type its address yourself or use its official app.",
            "Suspicious or unverified link present.",
            "now",
        )
    if _has(
        result,
        "email_exec_attachment",
        "email_double_ext",
        "email_risky_attachment",
        "pdf_javascript",
        "pdf_open_action",
    ):
        add(
            "no_open_file",
            "Do not open the attachment or file. If you need it, ask the sender through a separate, trusted channel.",
            "Risky file type or active content detected.",
            "now",
        )
    add(
        "verify_official",
        "Contact the organisation yourself using a number or website you already trust (printed on your card or bill, or its official site). Do not use contact details from the message.",
        "The sender's identity is unverified.",
        "soon" if label != "high_risk" else "now",
    )
    if "healthcare" in dims:
        add(
            "verify_health",
            "For hospital, clinic or insurance requests, call the provider on the number from its official website or your own documents. Do not share health records or insurance IDs over chat.",
            "Healthcare context with a payment or data request.",
            "soon",
        )
    if _has(result, "emergency_claim", "new_number", "secrecy"):
        add(
            "verify_person",
            "If someone claims to be a family member in trouble, call them on their usual number or ask another relative before sending anything.",
            "Family-emergency pattern.",
            "now",
        )
    add(
        "preserve_evidence",
        "Keep the message. Take screenshots showing the sender, time and any links or numbers, and do not delete anything. Write down any payment details already shared.",
        "Evidence helps your bank and the authorities.",
        "soon",
    )
    if chain and chain.get("status") in ("likely_coordinated", "possibly_related"):
        add(
            "keep_together",
            f"{len(chain['event_ids'])} of your submissions appear linked. Keep them together when you report, so the pattern is visible.",
            "Linked events in ThreatChain.",
            "soon",
        )
    add(
        "report",
        "Report suspected fraud communications through the official channels below. Reporting does not require you to have lost money.",
        "Helps protect others.",
        "soon",
    )

    already = [
        {
            "if": "You already paid or transferred money",
            "do": "Call your bank on its official number immediately, then call 1930 or file at cybercrime.gov.in as soon as possible.",
        },
        {
            "if": "You shared an OTP, card details or banking password",
            "do": "Contact your bank now to block the card or account, then change passwords from a device you trust.",
        },
        {
            "if": "You installed an app or gave remote access",
            "do": "Disconnect the device from the internet, uninstall the app, change important passwords from another device and tell your bank.",
        },
        {
            "if": "You clicked a link or entered a password",
            "do": "Change that password everywhere you use it, turn on two-step verification and check recent account activity.",
        },
        {
            "if": "You shared Aadhaar, PAN or other ID documents",
            "do": "Watch your accounts and credit activity closely and include this in your report to the cybercrime portal.",
        },
    ]
    order = {"now": 0, "soon": 1, "optional": 2}
    actions.sort(key=lambda a: order[a["urgency"]])
    return {
        "actions": actions,
        "if_already_acted": already,
        "reporting": REPORTING_IN,
        "never_automatic": _NEVER,
        "region": "IN",
    }


_NEVER = "CYBERQUENCE AI only gives recommendations. It never makes payments, sends messages, blocks numbers or reports anyone on your behalf."
