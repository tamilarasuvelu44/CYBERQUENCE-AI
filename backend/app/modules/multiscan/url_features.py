"""Safe, offline URL analysis. The URL is only PARSED, never fetched or resolved."""

import re
from urllib.parse import parse_qsl, unquote, urlsplit

from .indicators import Indicator, noisy_or

SHORTENERS = {
    "bit.ly",
    "tinyurl.com",
    "t.co",
    "goo.gl",
    "is.gd",
    "cutt.ly",
    "rb.gy",
    "ow.ly",
    "shorturl.at",
    "tiny.cc",
    "rebrand.ly",
    "t.ly",
    "s.id",
}
SUSPICIOUS_TLDS = {
    "zip",
    "mov",
    "xyz",
    "top",
    "click",
    "work",
    "gq",
    "tk",
    "ml",
    "cf",
    "ga",
    "icu",
    "buzz",
    "cyou",
    "rest",
    "support",
    "country",
    "stream",
    "loan",
    "men",
    "download",
    "su",
}
SECOND_LEVEL = {"co", "com", "org", "net", "gov", "nic", "ac", "edu", "res"}
LOGIN_WORDS = {
    "login",
    "signin",
    "verify",
    "verification",
    "secure",
    "update",
    "account",
    "kyc",
    "wallet",
    "confirm",
    "banking",
    "password",
    "reactivate",
}

_SBI = {"sbi.co.in", "onlinesbi.sbi", "onlinesbi.com", "sbi.bank.in"}
_HDFC = {"hdfcbank.com", "hdfc.com", "hdfcbank.net"}
_ICICI = {"icicibank.com", "icici.com"}
_AXIS = {"axisbank.com"}
_AMAZON = {
    "amazon.in",
    "amazon.com",
    "amazon.co.uk",
    "amzn.in",
    "amzn.to",
    "amazonaws.com",
}
_GOOGLE = {
    "google.com",
    "google.co.in",
    "goo.gl",
    "gstatic.com",
    "googleusercontent.com",
}
_MS = {"microsoft.com", "live.com", "office.com", "outlook.com", "microsoftonline.com"}
BRANDS: dict[str, set[str]] = {
    "sbi": _SBI,
    "onlinesbi": _SBI,
    "hdfc": _HDFC,
    "hdfcbank": _HDFC,
    "icici": _ICICI,
    "icicibank": _ICICI,
    "axisbank": _AXIS,
    "paytm": {"paytm.com", "paytm.in"},
    "phonepe": {"phonepe.com"},
    "irctc": {"irctc.co.in"},
    "amazon": _AMAZON,
    "flipkart": {"flipkart.com"},
    "google": _GOOGLE,
    "microsoft": _MS,
    "paypal": {"paypal.com"},
    "apple": {"apple.com", "icloud.com"},
    "netflix": {"netflix.com"},
    "facebook": {"facebook.com", "fb.com"},
    "instagram": {"instagram.com"},
    "whatsapp": {"whatsapp.com", "whatsapp.net"},
}

def is_official_domain(registrable_domain: str) -> bool:
    """Return whether a registrable domain is in the tool's short, local allowlist."""
    return any(registrable_domain in domains for domains in BRANDS.values())
_HOMOGLYPH = str.maketrans({"0": "o", "1": "l", "3": "e", "5": "s", "$": "s"})
_IPV4 = re.compile(r"^\d{1,3}(\.\d{1,3}){3}$")


def registrable_domain(host: str) -> str:
    """Heuristic eTLD+1 (no public-suffix list offline). Good enough for .com/.in/.co.in style names."""
    labels = host.lower().strip(".").split(".")
    if len(labels) <= 2:
        return ".".join(labels)
    if len(labels[-1]) == 2 and labels[-2] in SECOND_LEVEL:
        return ".".join(labels[-3:])
    return ".".join(labels[-2:])


def _levenshtein(a: str, b: str) -> int:
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def normalize_url(raw: str) -> str:
    raw = raw.strip()
    if not re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*://", raw):
        raw = "http://" + raw  # only for parsing; we never connect to it
    return raw


def extract_features(raw_url: str) -> dict | None:
    url = normalize_url(raw_url)
    try:
        parts = urlsplit(url)
        host = (parts.hostname or "").lower()
    except ValueError:
        return None
    if not host:
        return None
    reg = registrable_domain(host)
    labels = host.split(".")
    tld = labels[-1]
    tokens = re.split(r"[.\-_]", host) + re.split(
        r"[/\-_.?=&]", unquote(parts.path.lower())
    )
    brand_hits = sorted(
        {
            b
            for b in BRANDS
            if b in tokens
            or (len(b) >= 5 and any(b in t for t in tokens[: len(host.split(".")) * 3]))
        }
    )
    main_label = registrable_domain(host).split(".")[0]
    lookalike = None
    for b in BRANDS:
        if reg in BRANDS[b]:
            continue
        for tok in re.split(r"[-_]", main_label):
            nt = tok.translate(_HOMOGLYPH)
            if nt == b and tok != b or len(b) >= 7 and _levenshtein(nt, b) == 1:
                lookalike = b
    mismatched = [b for b in brand_hits if reg not in BRANDS[b]]
    return {
        "url": raw_url.strip()[:300],
        "scheme": parts.scheme,
        "host": host,
        "registrable_domain": reg,
        "tld": tld,
        "is_ip": bool(_IPV4.match(host)),
        "has_at": "@" in parts.netloc,
        "has_punycode": any(l.startswith("xn--") for l in labels),
        "is_shortener": reg in SHORTENERS,
        "tld_suspicious": tld in SUSPICIOUS_TLDS,
        "uses_https": parts.scheme == "https",
        "subdomain_depth": max(0, len(labels) - len(reg.split("."))),
        "length": len(url),
        "host_hyphens": host.count("-"),
        "pct_encoded": url.count("%"),
        "login_words": sorted({w for w in LOGIN_WORDS if w in tokens}),
        "brand_mismatch": mismatched,
        "lookalike_of": lookalike,
        "param_count": len(parse_qsl(parts.query)),
    }


def url_indicators(raw_url: str) -> tuple[list[Indicator], dict | None]:
    f = extract_features(raw_url)
    if f is None:
        return [], None
    u, out = f["url"], []

    def add(id_, cat, desc, w, ev, strong=False):
        out.append(Indicator(id_, cat, desc, w, ev, strong))

    if f["is_ip"]:
        add(
            "url_ip_host",
            "url_deception",
            "Address uses a raw IP instead of a domain name",
            0.45,
            f["host"],
            True,
        )
    if f["has_at"]:
        add(
            "url_at_symbol",
            "url_deception",
            "URL contains '@', which can hide the real destination",
            0.30,
            u,
            True,
        )
    if f["has_punycode"]:
        add(
            "url_punycode",
            "url_deception",
            "Domain uses punycode (xn--), which can disguise look-alike characters",
            0.25,
            f["host"],
            True,
        )
    if f["brand_mismatch"]:
        b = ", ".join(f["brand_mismatch"])
        add(
            "url_brand_mismatch",
            "url_deception",
            f"Mentions '{b}' but the registered domain is not on this tool's list of official domains for it",
            0.45,
            f["registrable_domain"],
            True,
        )
    if f["lookalike_of"]:
        add(
            "url_lookalike",
            "url_deception",
            f"Domain name resembles '{f['lookalike_of']}' (character substitution)",
            0.40,
            f["registrable_domain"],
            True,
        )
    if f["is_shortener"]:
        add(
            "url_shortener",
            "link",
            "Link shortener hides the final destination (not expanded: this tool never visits links)",
            0.15,
            f["host"],
        )
    if f["tld_suspicious"]:
        add(
            "url_tld",
            "link",
            f"Top-level domain .{f['tld']} is frequently abused (weak signal; many legitimate sites use it)",
            0.15,
            f["host"],
        )
    if not f["uses_https"] and f["scheme"] in ("http", ""):
        add("url_no_https", "link", "Link does not use HTTPS (weak signal)", 0.08, u)
    if f["subdomain_depth"] >= 3:
        add(
            "url_deep_subdomain",
            "link",
            "Unusually many subdomain levels",
            0.15,
            f["host"],
        )
    if f["host_hyphens"] >= 3:
        add("url_hyphens", "link", "Domain contains many hyphens", 0.10, f["host"])
    if f["pct_encoded"] >= 5:
        add("url_encoding", "link", "Heavy percent-encoding in the URL", 0.10, u)
    if f["login_words"] and (f["brand_mismatch"] or f["lookalike_of"] or f["is_ip"]):
        add(
            "url_login_words",
            "link",
            "Account/login wording combined with a mismatched domain",
            0.15,
            ", ".join(f["login_words"]),
        )
    if f["length"] > 120:
        add("url_long", "link", "Very long URL", 0.05, f"{f['length']} characters")
    return out, f


def score_url(raw_url: str) -> float:
    inds, _ = url_indicators(raw_url)
    return noisy_or([i.weight for i in inds])
