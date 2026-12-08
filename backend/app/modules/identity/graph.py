"""IdentityGraph: who claims to be whom, and which contacts they used. Uses NetworkX.
Trust vocabulary (never 'verified' by this system):
  matches_user_trusted_record      - matches a contact the USER recorded as official (user-supplied evidence)
  conflicts_with_user_trusted_record
  consistent_with_builtin_domain_list / inconsistent_with_builtin_domain_list - weak, incomplete built-in list
  unverified                       - nothing to compare against"""

from dataclasses import dataclass, field
from datetime import datetime

import networkx as nx

from ..multiscan.indicators import Indicator
from ..multiscan.url_features import BRANDS

CONTACT_TYPES = {"domain", "phone", "email", "upi"}


@dataclass
class Event:
    id: str
    kind: str
    created_at: datetime
    label: str
    risk: float | None
    preview: str
    strong_ids: set[str] = field(default_factory=set)
    entities: list[tuple[str, str, str]] = field(
        default_factory=list
    )  # (type, value, snippet)


@dataclass(frozen=True)
class Trusted:
    org: str
    kind: str
    value: str


def _status(org: str, ctype: str, cval: str, trusted: list[Trusted]) -> tuple[str, str]:
    mine = [t for t in trusted if t.org == org and t.kind == ctype]
    if mine:
        if any(t.value == cval for t in mine):
            return (
                "matches_user_trusted_record",
                f"You recorded this {ctype} as official for {org} (user-supplied; not independently verified).",
            )
        return (
            "conflicts_with_user_trusted_record",
            f"You recorded different {ctype}(s) as official for {org}, and this one is not among them.",
        )
    if ctype == "domain" and org in BRANDS:
        if cval in BRANDS[org]:
            return (
                "consistent_with_builtin_domain_list",
                f"Domain is on this tool's short list of official domains for {org}. This is not verification.",
            )
        return (
            "inconsistent_with_builtin_domain_list",
            f"Domain is not on this tool's short, incomplete list of official domains for {org}. Not proof of anything.",
        )
    return "unverified", "Nothing available to compare this contact against."


def claim_relationships(
    entities: list[tuple[str, str, str]], trusted: list[Trusted]
) -> list[dict]:
    orgs = [e for e in entities if e[0] == "org"]
    contacts = [e for e in entities if e[0] in CONTACT_TYPES]
    out = []
    for _, org, osnip in orgs:
        for ctype, cval, csnip in contacts:
            st, basis = _status(org, ctype, cval, trusted)
            out.append(
                {
                    "org": org,
                    "contact_type": ctype,
                    "contact": cval,
                    "status": st,
                    "basis": basis,
                    "provenance": {"org_snippet": osnip, "contact_snippet": csnip},
                }
            )
    return out


def identity_indicators(rels: list[dict]) -> list[Indicator]:
    """Only a conflict with something the USER recorded counts as an indicator."""
    seen, out = set(), []
    for r in rels:
        if (
            r["status"] == "conflicts_with_user_trusted_record"
            and (r["org"], r["contact"]) not in seen
        ):
            seen.add((r["org"], r["contact"]))
            out.append(
                Indicator(
                    "identity_conflict",
                    "impersonation",
                    f"Claims to be {r['org']} but the {r['contact_type']} differs from the one you recorded as official",
                    0.45,
                    r["contact"],
                    True,
                )
            )
    return out


def build_graph(
    events: list[Event],
    trusted: list[Trusted],
    ignore: set[tuple[str, str]] | None = None,
) -> dict:
    ignore = ignore or set()
    g = nx.Graph()
    for e in events:
        g.add_node(
            f"e:{e.id}",
            type="event",
            label=e.preview[:50],
            risk=e.risk,
            verdict=e.label,
            kind=e.kind,
        )
        for t, v, snip in e.entities:
            if (t, v) in ignore:
                continue
            g.add_node(f"n:{t}:{v}", type=t, label=v)
            g.add_edge(f"e:{e.id}", f"n:{t}:{v}", relation="mentions", snippet=snip)
        for r in claim_relationships(e.entities, trusted):
            a, b = f"n:org:{r['org']}", f"n:{r['contact_type']}:{r['contact']}"
            if g.has_node(a) and g.has_node(b):
                g.add_edge(
                    a,
                    b,
                    relation="claims_contact",
                    status=r["status"],
                    basis=r["basis"],
                    event=e.id,
                )
    hubs = sorted(
        (
            {
                "type": d["type"],
                "value": d["label"],
                "events": sum(1 for x in g.neighbors(n) if x.startswith("e:")),
            }
            for n, d in g.nodes(data=True)
            if d["type"] not in ("event", "org", "person")
        ),
        key=lambda h: -h["events"],
    )
    return {
        "nodes": [{"id": n, **d} for n, d in g.nodes(data=True)],
        "edges": [{"source": a, "target": b, **d} for a, b, d in g.edges(data=True)],
        "hubs": [h for h in hubs if h["events"] >= 2][:10],
        "components": nx.number_connected_components(g),
    }
