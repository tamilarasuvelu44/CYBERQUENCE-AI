"""ThreatChain: connect a user's OWN saved events that appear related, and explain exactly why.
Rules (from the project brief):
  * a shared keyword is never enough; the only strong link is a shared hard identifier
    (phone, UPI id, e-mail address, non-official domain);
  * a 'possible' link needs the same claimed organisation AND overlapping strong indicators AND both events flagged AND <= 14 days apart;
  * chains are only reported if at least one member is flagged on its own;
  * output language is 'likely coordinated' / 'possibly related', never 'proven'."""

import hashlib
from itertools import combinations

import networkx as nx

from ..identity.graph import Event
from ..multiscan.indicators import noisy_or
from ..multiscan.url_features import BRANDS

HARD = {"phone", "upi", "email", "domain"}
COMMON_DOMAINS = {
    "google.com",
    "gmail.com",
    "outlook.com",
    "yahoo.com",
    "hotmail.com",
    "icloud.com",
    "wa.me",
    "whatsapp.com",
    "t.me",
    "telegram.org",
    "youtube.com",
    "facebook.com",
    "instagram.com",
}
OFFICIAL = set().union(*BRANDS.values()) | COMMON_DOMAINS
FLAGGED = {"suspicious", "high_risk"}
CAVEAT = (
    "Links are based only on identifiers in what you submitted. A shared identifier suggests the messages may be related; "
    "it does not prove the same person or group is responsible."
)


def _jaccard(a: set, b: set) -> float:
    return len(a & b) / len(a | b) if a and b else 0.0


def build_chains(
    events: list[Event],
    ignore: set[tuple[str, str]] | None = None,
    pattern_days: int = 14,
    dismissed: set[frozenset] | None = None,
) -> list[dict]:
    ignore = ignore or set()
    dismissed = dismissed or set()
    by_id = {e.id: e for e in events}
    index: dict[tuple[str, str], list[str]] = {}
    for e in events:
        for t, v, _ in e.entities:
            if (
                t in HARD
                and (t, v) not in ignore
                and not (t == "domain" and v in OFFICIAL)
            ):
                index.setdefault((t, v), []).append(e.id)

    links: dict[frozenset, dict] = {}
    for (t, v), ids in index.items():
        for a, b in combinations(sorted(set(ids)), 2):
            L = links.setdefault(
                frozenset((a, b)), {"strength": "strong", "reasons": [], "shared": []}
            )
            L["reasons"].append(
                f"Both involve the same {t.replace('upi', 'UPI id')}: {v}"
            )
            L["shared"].append((t, v))
    for a, b in combinations(events, 2):
        key = frozenset((a.id, b.id))
        if key in links or not (a.label in FLAGGED and b.label in FLAGGED):
            continue
        orgs = {v for t, v, _ in a.entities if t == "org"} & {
            v for t, v, _ in b.entities if t == "org"
        }
        j = _jaccard(a.strong_ids, b.strong_ids)
        gap = abs((a.created_at - b.created_at).total_seconds()) / 86400
        if orgs and j >= 0.5 and gap <= pattern_days:
            links[key] = {
                "strength": "possible",
                "shared": [],
                "reasons": [
                    f"Both claim to be {', '.join(sorted(orgs))}, show similar warning signs "
                    f"({', '.join(sorted(a.strong_ids & b.strong_ids))}) and were {gap:.0f} day(s) apart"
                ],
            }

    for d in dismissed:  # links the user reviewed and rejected
        links.pop(d, None)
    g = nx.Graph()
    g.add_nodes_from(by_id)
    for k, L in links.items():
        a, b = tuple(k)
        g.add_edge(a, b, **L)

    chains = []
    for comp in nx.connected_components(g):
        if len(comp) < 2:
            continue
        members = sorted((by_id[i] for i in comp), key=lambda e: e.created_at)
        if not any(m.label in FLAGGED for m in members):
            continue  # linked but nothing suspicious: not a threat chain
        sub = g.subgraph(comp)
        strong = [
            (a, b, d) for a, b, d in sub.edges(data=True) if d["strength"] == "strong"
        ]
        status = "likely_coordinated" if strong else "possibly_related"
        risks = [m.risk or 0.0 for m in members]
        indiv_max = max(risks)
        bonus = min(3, len(strong)) * 0.10 if indiv_max >= 0.30 else 0.0
        connected = (
            round(1 - (1 - noisy_or(risks) * 0.5 - indiv_max * 0.5) * (1 - bonus), 3)
            if bonus
            else round(indiv_max, 3)
        )
        shared_counts: dict[tuple[str, str], int] = {}
        for a, b, d in sub.edges(data=True):
            for s in d["shared"]:
                shared_counts[s] = shared_counts.get(s, 0) + 1
        common = {
            i
            for i in members[0].strong_ids
            if sum(i in m.strong_ids for m in members) >= 2
        }
        for m in members[1:]:
            common |= {
                i for i in m.strong_ids if sum(i in x.strong_ids for x in members) >= 2
            }
        chains.append(
            {
                "id": hashlib.sha1("|".join(sorted(comp)).encode()).hexdigest()[:12],
                "status": status,
                "event_ids": [m.id for m in members],
                "events": [
                    {
                        "id": m.id,
                        "kind": m.kind,
                        "label": m.label,
                        "risk": m.risk,
                        "preview": m.preview,
                        "created_at": m.created_at.isoformat(),
                    }
                    for m in members
                ],
                "links": [
                    {"a": a, "b": b, "strength": d["strength"], "reasons": d["reasons"]}
                    for a, b, d in sub.edges(data=True)
                ],
                "shared_identifiers": [
                    {"type": t, "value": v, "events": c + 1}
                    for (t, v), c in shared_counts.items()
                ],
                "common_indicators": sorted(common),
                "individual_max_score": round(indiv_max, 3),
                "connected_score": connected,
                "span_days": round(
                    (members[-1].created_at - members[0].created_at).total_seconds()
                    / 86400,
                    1,
                ),
                "channels": sorted({m.kind for m in members}),
                "caveat": CAVEAT,
            }
        )
    return sorted(chains, key=lambda c: (-c["connected_score"], c["id"]))
