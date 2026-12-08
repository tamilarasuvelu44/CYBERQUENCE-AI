"""Extract identifiers and claims from submitted text. Everything returned is OBSERVED in the input; none of it is verified."""

import re
from dataclasses import dataclass

from ..multiscan.rules import find_urls
from ..multiscan.url_features import extract_features, registrable_domain

_PHONE = re.compile(r"(?<![\d@.])(?:\+?91[\-\s]?)?([6-9]\d{4}[\-\s]?\d{5})(?!\d)")
_INTL_PHONE = re.compile(r"(?<![\d@.])\+(?!91)(\d{1,3}[\-\s]?\d{6,12})(?!\d)")
_EMAIL = re.compile(r"\b[\w.+\-]+@(?:[a-z0-9\-]+\.)+[a-z]{2,}\b", re.IGNORECASE)
_UPI = re.compile(
    r"(?<![\w.])([\w.\-]{2,40}@[a-z]{2,20})(?![\w.]*\.[a-z])", re.IGNORECASE
)
_PERSON = re.compile(
    r"\b(?:this is|i am|i'm|my name is|myself)\s+([A-Z][a-z]+(?:\s[A-Z][a-z]+)?)\b"
)
_HOSPITAL = re.compile(
    r"\b((?:[A-Z][\w']+\s){1,3}(?:Hospital|Clinic|Medical Centre|Medical Center))\b"
)
_AMOUNT = re.compile(
    r"(?:₹|rs\.?|inr)\s?([\d,]+(?:\.\d+)?)|\b([\d,]+(?:\.\d+)?)\s?(?:rupees)\b",
    re.IGNORECASE,
)
ORGS = {
    "sbi": "sbi",
    "hdfc": "hdfc",
    "icici": "icici",
    "axis bank": "axisbank",
    "rbi": "rbi",
    "income tax": "income tax",
    "trai": "trai",
    "cbi": "cbi",
    "customs": "customs",
    "fedex": "fedex",
    "dhl": "dhl",
    "india post": "india post",
    "amazon": "amazon",
    "flipkart": "flipkart",
    "paytm": "paytm",
    "phonepe": "phonepe",
    "microsoft": "microsoft",
    "irctc": "irctc",
    "apollo": "apollo",
    "canara": "canara",
    "kotak": "kotak",
}
_ORG_RE = re.compile(
    r"\b(" + "|".join(re.escape(k) for k in ORGS) + r")\b", re.IGNORECASE
)


@dataclass(frozen=True)
class Found:
    type: str
    value: str
    snippet: str


def normalise_phone(raw: str) -> str:
    d = re.sub(r"\D", "", raw)
    if len(d) >= 10 and d[-10] in "6789" and (len(d) == 10 or d.startswith("91")):
        return "+91" + d[-10:]
    return "+" + d


def extract_amounts(text: str) -> list[int]:
    out = []
    for m in _AMOUNT.finditer(text):
        g = (m.group(1) or m.group(2) or "").replace(",", "")
        try:
            out.append(int(float(g)))
        except ValueError:
            pass
    return sorted(set(out))[:5]


def extract_entities(
    text: str,
    extra_urls: list[str] | None = None,
    email_from: tuple[str, str] | None = None,
) -> list[Found]:
    """email_from = (display_name, address) for e-mails."""
    found: dict[tuple[str, str], Found] = {}

    def add(t: str, v: str, snip: str):
        v = v.strip().lower() if t != "person" else v.strip()
        if v and (t, v) not in found:
            found[(t, v)] = Found(t, v, re.sub(r"\s+", " ", snip).strip()[:160])

    for m in _PHONE.finditer(text):
        add(
            "phone",
            normalise_phone(m.group(0)),
            text[max(0, m.start() - 30) : m.end() + 10],
        )
    for m in _INTL_PHONE.finditer(text):
        add(
            "phone",
            normalise_phone("+" + m.group(1)),
            text[max(0, m.start() - 30) : m.end() + 10],
        )
    emails = set()
    for m in _EMAIL.finditer(text):
        add("email", m.group(0), m.group(0))
        emails.add(m.group(0).lower())
    for m in _UPI.finditer(text):
        v = m.group(1).lower()
        if not any(v in e for e in emails):
            add("upi", v, text[max(0, m.start() - 25) : m.end() + 5])
    for u in list(dict.fromkeys(find_urls(text) + list(extra_urls or []))):
        f = extract_features(u)
        if f:
            add(
                "domain", f["host"] if f["is_ip"] else f["registrable_domain"], f["url"]
            )
    for m in _ORG_RE.finditer(text):
        add(
            "org", ORGS[m.group(1).lower()], text[max(0, m.start() - 20) : m.end() + 30]
        )
    for m in _HOSPITAL.finditer(text):
        add("org", m.group(1).lower(), m.group(0))
    for m in _PERSON.finditer(text):
        add("person", m.group(1), m.group(0))
    if email_from:
        name, addr = email_from
        if addr:
            add("email", addr, f"From: {name} <{addr}>")
            add(
                "domain",
                registrable_domain(addr.rsplit("@", 1)[-1]),
                f"sender domain of {addr}",
            )
    return list(found.values())
