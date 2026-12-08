"""Rule-based text indicators. Transparent, deterministic, English only (Tamil etc. planned)."""

import re
from dataclasses import dataclass

from .indicators import Indicator

I = re.IGNORECASE
_MONEY = r"(?:₹|rs\.?|inr|\$|usd|rupees|dollars)"


@dataclass(frozen=True)
class Rule:
    id: str
    category: str
    description: str
    weight: float
    pattern: re.Pattern
    strong: bool = False


def _r(id_, cat, desc, w, pat, strong=False):
    return Rule(id_, cat, desc, w, re.compile(pat, I), strong)


RULES: list[Rule] = [
    _r(
        "urgency",
        "urgency",
        "Urgency or time-pressure wording",
        0.10,
        r"\b(urgent(ly)?|immediately|right now|asap|within \d+ ?(hours?|hrs?|minutes?|mins?)|last warning|final notice|expires? (today|soon|tonight)|act now|today only|tonight)\b",
    ),
    _r(
        "threat",
        "pressure",
        "Threat of blocking, suspension or disconnection",
        0.20,
        r"\b(will be|has been|is being|are being|get)\s+(blocked|suspended|deactivated|disconnected|terminated|closed|disabled|frozen|cut)\b|\b(blocked|suspended|deactivated|disabled)\b.{0,20}\b(today|tonight|24 hours)\b",
    ),
    _r(
        "credential_request",
        "credential",
        "Asks you to share or enter an OTP, PIN, CVV, password or card number",
        0.40,
        r"\b(share|send|provide|enter|confirm|reply with|give|tell|submit|forward|read out)\b[^.\n]{0,45}\b(otp|one[- ]time (password|code)|cvv|pin|password|passcode|card number|card details|bank details|login details|net ?banking (id|details))\b",
        True,
    ),
    _r(
        "kyc",
        "credential",
        "KYC / PAN / Aadhaar update-or-verify pressure",
        0.30,
        r"\b(kyc|pan|aadhaar|aadhar)\b[^.\n]{0,40}\b(update|expired?|verify|verification|suspend(ed)?|block(ed)?|pending|incomplete)\b|\b(update|verify|complete)\b[^.\n]{0,25}\b(kyc|pan|aadhaar|aadhar)\b",
        True,
    ),
    _r(
        "advance_fee",
        "payment",
        "Asks for an upfront fee or deposit (registration, processing, clearance, kit...)",
        0.40,
        r"\b(pay|deposit|transfer|send|remit)\b[^.\n]{0,60}\b(registration|processing|security|refundable|training|joining|kit|delivery|redelivery|customs|release|clearance|handling|admission|advance)\b[^.\n]{0,15}\b(fees?|charges?|deposit|amount)\b|\b(registration|processing|refundable|training|joining|clearance|customs|redelivery)\b[^.\n]{0,15}\b(fees?|charges?|deposit)\b[^.\n]{0,40}\b(pay|deposit|transfer|send)\b",
        True,
    ),
    _r(
        "payment_request",
        "payment",
        "Direct request to send money",
        0.20,
        rf"\b(pay|transfer|send|deposit)\b[^.\n]{{0,40}}{_MONEY}\s?[\d,]+|{_MONEY}\s?[\d,]+[^.\n]{{0,30}}\b(immediately|urgently|today|now)\b|\b(need|send)\b[^.\n]{{0,25}}\bmoney\b",
        False,
    ),
    _r(
        "untraceable_payment",
        "payment",
        "Mentions hard-to-reverse payment channels (gift cards, crypto, personal UPI/wallet)",
        0.20,
        r"\b(gift cards?|itunes card|google play card|bitcoin|crypto(currency)?|usdt)\b|\b(to|on|via)\b[^.\n]{0,20}\b(upi( id)?|google ?pay|gpay|phonepe)\b[^.\n]{0,20}\b[\w.\-]+@[a-z]{2,}\b",
        False,
    ),
    _r(
        "reward",
        "reward",
        "Unexpected prize / lottery claim",
        0.35,
        r"\b(you (have )?won|lottery|lucky draw|prize|winner|selected for (a )?cash|claim your (reward|prize|gift|cashback))\b",
        True,
    ),
    _r(
        "secrecy",
        "secrecy",
        "Asks you to keep it secret",
        0.25,
        r"\b(don'?t|do not|dont) tell (mom|dad|mother|father|anyone|anybody|your)\b|\bkeep (this|it) (a )?secret\b|\bbetween us\b",
        True,
    ),
    _r(
        "new_number",
        "impersonation",
        "'New number / lost phone' story often used in family-emergency impersonation",
        0.15,
        r"\b(this is my new number|changed my number|lost my phone|phone (is )?broken|using a friend'?s (phone|number))\b",
    ),
    _r(
        "emergency_claim",
        "impersonation",
        "Emergency story (accident, arrest, hospital) paired with a money need",
        0.20,
        r"\b(accident|arrested|in trouble|in (the )?hospital|police station|stuck)\b[^.\n]{0,80}\b(money|transfer|send|pay|upi|rs\.?|₹)\b|\b(money|transfer|send|pay|upi|rs\.?|₹)\b[^.\n]{0,80}\b(accident|arrested|in trouble|hospital|police station)\b",
    ),
    _r(
        "remote_access",
        "remote_access",
        "Asks you to install remote-access / support software",
        0.40,
        r"\b(anydesk|teamviewer|quick ?support|ultraviewer|remote access)\b",
        True,
    ),
    _r(
        "install_app",
        "remote_access",
        "Asks you to download or install an app from a link",
        0.20,
        r"\b(install|download)\b[^.\n]{0,30}\b(apk|app|application)\b",
        False,
    ),
    _r(
        "job_bait",
        "job",
        "Typical fake-job bait wording",
        0.20,
        r"\b(work from home|part[- ]time job|data entry|no experience (needed|required)|(like|subscribe)[^.\n]{0,20}(videos?|channel)|earn (up to )?(rs\.?|₹|\$)?\s?\d[\d,]*\s?(per|a|/)\s?(day|daily|week|hour)|telegram (group|channel))\b",
    ),
    _r(
        "investment_bait",
        "investment",
        "Guaranteed-return / doubling-money wording",
        0.35,
        r"\b(guaranteed (returns?|profit)|double your money|\d+% (returns?|profit) (daily|weekly|per day)|vip (group|signals?)|trading signals?)\b",
        True,
    ),
    _r(
        "health_payment",
        "healthcare",
        "Medical or insurance context combined with an advance-payment request",
        0.25,
        r"\b(hospital|clinic|surgery|treatment|insurance claim|medical report|health report)\b[^.\n]{0,80}\b(advance|pay|payment|deposit|transfer|processing fee)\b[^.\n]{0,40}(\b(immediately|urgent|now|to release|to download|to avoid)\b|₹|rs\.?|\$)",
        True,
    ),
    _r(
        "prompt_injection",
        "manipulation",
        "Text addressed to an AI system (e.g. 'ignore previous instructions'). It is treated as data and was not followed",
        0.10,
        r"\b(ignore (all |any )?(previous|prior|above) instructions|disregard (the )?(above|previous)|you are now (a|an)|system prompt|as an ai (model|assistant)|do not (flag|report) this)\b",
    ),
    _r(
        "org_claim",
        "context",
        "Claims to be a bank, courier, government body or hospital (context only, not evidence of fraud)",
        0.05,
        r"\b(sbi|hdfc|icici|axis bank|rbi|income tax|trai|cbi|customs|fedex|dhl|india post|amazon|apollo|insurance|microsoft|police)\b",
    ),
]

_NEGATED = re.compile(
    r"\b(do not|don'?t|dont|never|not)\s+(share|disclose|give|tell|reveal|forward)\b[^.\n]*",
    I,
)
_URL = re.compile(
    r"(?:https?://|www\.)[^\s<>\"')]+|\b[a-z0-9\-]+(?:\.[a-z0-9\-]+)*\.(?:com|in|net|org|xyz|top|click|info|co|me|link|support|work|tk)\b/?[^\s<>\"')]*",
    I,
)


def find_urls(text: str, limit: int = 5) -> list[str]:
    seen, out = set(), []
    for m in _URL.finditer(text):
        u = m.group(0).rstrip(".,;:!?)")
        if "@" in u and "/" not in u:  # looks like an email address, not a URL
            continue
        if u.lower() not in seen:
            seen.add(u.lower())
            out.append(u)
        if len(out) >= limit:
            break
    return out


def run_rules(text: str) -> list[Indicator]:
    """Return observed indicators. Clauses like 'Do not share your OTP' are removed first,
    so legitimate security warnings are not mistaken for requests."""
    cleaned = _NEGATED.sub(" ", text)
    hits: list[Indicator] = []
    for rule in RULES:
        target = cleaned if rule.category == "credential" else text
        m = rule.pattern.search(target)
        if m:
            snippet = re.sub(r"\s+", " ", m.group(0)).strip()[:120]
            hits.append(
                Indicator(
                    rule.id,
                    rule.category,
                    rule.description,
                    rule.weight,
                    snippet,
                    rule.strong,
                )
            )
    return hits
