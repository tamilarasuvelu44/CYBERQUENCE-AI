"""Parse a raw .eml / pasted email WITHOUT rendering or executing anything.
Attachments are inspected by file name and type only; their content is never opened."""

import re
from email import policy
from email.parser import BytesParser
from email.utils import parseaddr
from html.parser import HTMLParser

from .indicators import Indicator
from .url_features import BRANDS, registrable_domain

EXEC_EXT = {
    "exe",
    "scr",
    "js",
    "vbs",
    "bat",
    "cmd",
    "com",
    "pif",
    "jar",
    "msi",
    "lnk",
    "hta",
    "ps1",
    "wsf",
    "apk",
    "iso",
    "img",
}
RISKY_EXT = {"html", "htm", "docm", "xlsm", "pptm", "zip", "rar", "7z"}
_DOUBLE_EXT = re.compile(
    r"\.\w{2,4}\.(exe|scr|js|vbs|bat|cmd|com|pif|lnk|hta)$", re.IGNORECASE
)
_AUTH = re.compile(
    r"\b(spf|dkim|dmarc)=(fail|softfail|permerror|temperror)\b", re.IGNORECASE
)
_LOOKS_LIKE_URL = re.compile(
    r"^(?:https?://)?([a-z0-9\-]+(?:\.[a-z0-9\-]+)+)", re.IGNORECASE
)


class _Html(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links: list[tuple[str, str]] = []
        self.text: list[str] = []
        self._href = None
        self._buf: list[str] = []
        self._skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self._skip += 1
        if tag == "a":
            self._href = dict(attrs).get("href")
            self._buf = []

    def handle_endtag(self, tag):
        if tag in ("script", "style") and self._skip:
            self._skip -= 1
        if tag == "a" and self._href is not None:
            self.links.append((self._href, "".join(self._buf).strip()))
            self._href = None

    def handle_data(self, data):
        if self._skip:
            return
        self.text.append(data)
        if self._href is not None:
            self._buf.append(data)


def _domain_of(addr: str) -> str:
    return registrable_domain(addr.rsplit("@", 1)[-1]) if "@" in addr else ""


def parse_email(raw: str) -> dict:
    msg = BytesParser(policy=policy.default).parsebytes(raw.encode("utf-8", "replace"))
    subject = str(msg.get("Subject", "") or "")[:200]
    disp_name, from_addr = parseaddr(str(msg.get("From", "") or ""))
    reply_addr = parseaddr(str(msg.get("Reply-To", "") or ""))[1]
    return_addr = parseaddr(str(msg.get("Return-Path", "") or ""))[1]
    auth = str(msg.get("Authentication-Results", "") or "")

    plain, html_parts, attachments = "", [], []
    for part in msg.walk():
        ctype = part.get_content_type()
        fname = part.get_filename()
        try:
            if fname:
                payload = part.get_payload(decode=True) or b""
                attachments.append(
                    {
                        "filename": str(fname)[:120],
                        "content_type": ctype,
                        "size": len(payload),
                    }
                )
            elif ctype == "text/plain" and not plain:
                plain = part.get_content()
            elif ctype == "text/html":
                html_parts.append(part.get_content())
        except Exception:  # malformed part: skip it, do not crash
            continue

    links: list[tuple[str, str]] = []
    html_text = ""
    for h in html_parts:
        p = _Html()
        try:
            p.feed(h[:500_000])
        except Exception:
            pass
        links += p.links
        html_text += " ".join(p.text)
    body = (plain or html_text).strip()
    if not msg.keys() and not body:
        body = raw  # user pasted only the message body
    return {
        "subject": subject,
        "from_name": disp_name,
        "from_addr": from_addr,
        "reply_to": reply_addr,
        "return_path": return_addr,
        "auth_results": auth,
        "body": body[:20_000],
        "links": links[:50],
        "attachments": attachments[:20],
        "has_headers": bool(msg.keys()),
    }


def header_indicators(p: dict) -> tuple[list[Indicator], list[str]]:
    out, missing = [], []
    from_dom = _domain_of(p["from_addr"])
    if p["reply_to"] and from_dom and _domain_of(p["reply_to"]) not in ("", from_dom):
        out.append(
            Indicator(
                "email_reply_to_mismatch",
                "email_header",
                "Reply-To domain differs from the From domain (also happens with legitimate mailing lists)",
                0.25,
                f"From {from_dom} / Reply-To {_domain_of(p['reply_to'])}",
            )
        )
    if (
        p["return_path"]
        and from_dom
        and _domain_of(p["return_path"]) not in ("", from_dom)
    ):
        out.append(
            Indicator(
                "email_return_path_mismatch",
                "email_header",
                "Return-Path domain differs from the From domain",
                0.10,
                f"{_domain_of(p['return_path'])} vs {from_dom}",
            )
        )
    name_tokens = set(re.split(r"[^a-z0-9]+", p["from_name"].lower()))
    for brand, official in BRANDS.items():
        if brand in name_tokens and from_dom and from_dom not in official:
            out.append(
                Indicator(
                    "email_display_name_brand",
                    "impersonation",
                    f"Display name mentions '{brand}' but the sending domain is not on the official-domain list for it",
                    0.35,
                    f"'{p['from_name']}' <{p['from_addr']}>",
                    True,
                )
            )
            break
    m = _AUTH.findall(p["auth_results"])
    if m:
        out.append(
            Indicator(
                "email_auth_fail",
                "email_header",
                "Receiving server recorded a failed sender-authentication check (header as written by the server; not re-verified here)",
                0.25,
                ", ".join(f"{a}={b}" for a, b in m),
            )
        )
    elif not p["auth_results"]:
        missing.append(
            "No Authentication-Results header (SPF/DKIM/DMARC) in the pasted email, so sender authentication could not be assessed."
        )
    if not p["has_headers"]:
        missing.append(
            "Only a message body was provided; no sender headers were available."
        )

    for a in p["attachments"]:
        name = a["filename"]
        ext = name.rsplit(".", 1)[-1].lower() if "." in name else ""
        if _DOUBLE_EXT.search(name):
            out.append(
                Indicator(
                    "email_double_ext",
                    "attachment",
                    "Attachment name uses a double extension to disguise an executable",
                    0.40,
                    name,
                    True,
                )
            )
        elif ext in EXEC_EXT:
            out.append(
                Indicator(
                    "email_exec_attachment",
                    "attachment",
                    "Attachment is an executable/script/disk-image type (not opened by this tool)",
                    0.35,
                    name,
                    True,
                )
            )
        elif ext in RISKY_EXT:
            out.append(
                Indicator(
                    "email_risky_attachment",
                    "attachment",
                    "Attachment type is commonly used to deliver malware (macro, HTML, archive)",
                    0.20,
                    name,
                )
            )
    for href, text in p["links"]:
        m = _LOOKS_LIKE_URL.match(text.strip())
        h = _LOOKS_LIKE_URL.match(href.strip()) if href else None
        if m and h and registrable_domain(m.group(1)) != registrable_domain(h.group(1)):
            out.append(
                Indicator(
                    "email_link_text_mismatch",
                    "url_deception",
                    "A link's visible text shows one domain but it actually points to another",
                    0.40,
                    f"shows {registrable_domain(m.group(1))} -> goes to {registrable_domain(h.group(1))}",
                    True,
                )
            )
            break
    return out, missing
