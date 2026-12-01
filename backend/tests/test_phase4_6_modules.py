"""Pure-Python tests for IdentityGraph, ThreatChain, Consequence AI, Safety Actions and the Evidence Engine."""
from datetime import datetime, timedelta, timezone

from app.modules.consequence.assess import assess
from app.modules.evidence.report import build_report, to_html
from app.modules.identity.entities import extract_amounts, extract_entities, normalise_phone
from app.modules.identity.graph import Event, Trusted, build_graph, claim_relationships, identity_indicators
from app.modules.multiscan import analyze_text
from app.modules.safety.actions import recommend
from app.modules.threatchain.chain import build_chains

NOW = datetime(2026, 11, 30, tzinfo=timezone.utc)
RULES_ONLY = lambda _t: None  # noqa: E731


def ev(id_, text, days=0, trusted=()):
    f = extract_entities(text)
    tup = [(x.type, x.value, x.snippet) for x in f]
    r = analyze_text(text, RULES_ONLY, extra_indicators=identity_indicators(claim_relationships(tup, list(trusted))))
    return Event(id_, "text", NOW + timedelta(days=days), r["label"], r["risk_score"], text[:30],
                 {i["id"] for i in r["indicators"] if i["strong"]}, tup), r


FEE1 = "Work from home data entry job, earn Rs 2500 per day. Pay Rs 500 registration fee to UPI rahul99@okaxis to confirm."
FEE2 = "HR Dept: offer ready. Deposit Rs 1500 training kit charges via UPI rahul99@okaxis immediately to get joining letter."


def test_entity_extraction_and_normalisation():
    t = "Call 98765 43210 or +91-9876543210, UPI rahul99@okaxis, mail help@sbi-kyc.xyz, link http://sbi-kyc.xyz/login"
    got = {(f.type, f.value) for f in extract_entities(t)}
    assert ("phone", "+919876543210") in got and ("upi", "rahul99@okaxis") in got
    assert ("email", "help@sbi-kyc.xyz") in got and ("domain", "sbi-kyc.xyz") in got
    assert ("upi", "help@sbi") not in got
    assert normalise_phone("98765 43210") == "+919876543210"
    assert extract_amounts("Pay Rs 4,999 or 20000 rupees") == [4999, 20000]


def test_identity_conflict_uses_only_user_supplied_record():
    t = "HDFC ALERT: KYC pending. Update at http://hdfc-kyc-update.xyz/login"
    tup = [(f.type, f.value, f.snippet) for f in extract_entities(t)]
    none = claim_relationships(tup, [])
    assert {r["status"] for r in none} <= {"inconsistent_with_builtin_domain_list", "unverified"}
    assert identity_indicators(none) == []                                   # no user record -> no 'conflict' indicator
    mine = claim_relationships(tup, [Trusted("hdfc", "domain", "hdfcbank.com")])
    assert any(r["status"] == "conflicts_with_user_trusted_record" for r in mine)
    assert identity_indicators(mine)[0].id == "identity_conflict"
    ok = claim_relationships([("org", "hdfc", ""), ("domain", "hdfcbank.com", "")], [Trusted("hdfc", "domain", "hdfcbank.com")])
    assert ok[0]["status"] == "matches_user_trusted_record" and identity_indicators(ok) == []


def test_chain_links_on_shared_upi_and_explains_why():
    a, _ = ev("a", FEE1, 0)
    b, _ = ev("b", FEE2, 2)
    c, _ = ev("c", "Hey are we still meeting for lunch tomorrow?", 1)
    chains = build_chains([a, b, c])
    assert len(chains) == 1 and set(chains[0]["event_ids"]) == {"a", "b"}
    assert chains[0]["status"] == "likely_coordinated"
    assert "rahul99@okaxis" in chains[0]["links"][0]["reasons"][0]
    assert chains[0]["connected_score"] > chains[0]["individual_max_score"]       # connected > individual


def test_shared_keyword_alone_is_not_a_chain():
    a, _ = ev("a", "Your SBI account will be blocked today, share the OTP immediately", 0)
    b, _ = ev("b", "Thanks for contacting SBI, your appointment is on Friday", 1)
    assert build_chains([a, b]) == []


def test_all_benign_shared_contact_is_not_reported():
    a, _ = ev("a", "Hey call me on 98765 43210 about lunch", 0)
    b, _ = ev("b", "Reminder: dinner at 8, call 98765 43210 if late", 1)
    assert build_chains([a, b]) == []


def test_trusted_contact_is_ignored_for_linking():
    a, _ = ev("a", FEE1, 0)
    b, _ = ev("b", FEE2, 1)
    assert build_chains([a, b], ignore={("upi", "rahul99@okaxis")}) == []


def test_graph_hubs():
    a, _ = ev("a", FEE1, 0)
    b, _ = ev("b", FEE2, 1)
    g = build_graph([a, b], [])
    assert g["hubs"][0]["value"] == "rahul99@okaxis" and g["hubs"][0]["events"] == 2


def test_consequence_separates_severity_and_likelihood_with_evidence():
    _, r = ev("a", FEE1)
    c = assess(r, {"amounts_inr": [500, 2500]})
    fin = next(d for d in c["dimensions"] if d["id"] == "financial")
    assert fin["severity"] in ("moderate", "high") and fin["likelihood"] in ("possible", "likely")
    assert fin["supporting"] and all("evidence" in s for s in fin["supporting"]) and fin["uncertainty"]
    big = assess(r, {"amounts_inr": [150000]})
    assert next(d for d in big["dimensions"] if d["id"] == "financial")["severity"] == "severe"


def test_consequence_none_for_benign_and_unclear_for_unable():
    _, r = ev("a", "Hey are we still meeting for lunch tomorrow?")
    assert assess(r, {})["overall"] == {"severity": "none", "likelihood": "none_identified"}
    u = analyze_text("hi", RULES_ONLY)
    assert assess(u, {})["overall"]["likelihood"] == "unclear"


def test_safety_actions_are_context_sensitive_and_never_automatic():
    _, r = ev("a", "SBI fraud team: share the OTP you received immediately or your account will be blocked today")
    s = recommend(r, assess(r, {}))
    ids = [a["id"] for a in s["actions"]]
    assert "no_codes" in ids and "verify_official" in ids and ids[0] in ("no_codes", "pause_payment")
    assert any("1930" in x["do"] for x in s["if_already_acted"]) and s["reporting"]
    assert "never" in s["never_automatic"].lower()
    _, low = ev("b", "Hey are we still meeting for lunch tomorrow?")
    assert [a["id"] for a in recommend(low, assess(low, {}))["actions"]] == ["verify_if_unexpected"]


def test_report_separates_facts_claims_inferences_and_escapes_html():
    t = "This is Rahul from SBI. Share the OTP immediately <script>alert(1)</script>"
    tup = [(f.type, f.value, f.snippet) for f in extract_entities(t)]
    r = analyze_text(t, RULES_ONLY)
    r["identity"] = {"relationships": claim_relationships(tup, [])}
    r["consequence"] = assess(r, {})
    r["safety"] = recommend(r, r["consequence"])
    rep = build_report("id1", "2026-11-30", r)
    types = {f["type"] for f in rep["findings"]}
    assert {"fact", "inference"} <= types and rep["assumptions"] and rep["missing_evidence"]
    assert rep["uncertainty"]["confidence_basis"].startswith("Qualitative")
    hostile = {**rep, "markdown": rep["markdown"] + "\n- <script>alert(1)</script>"}   # simulate hostile content reaching the report
    assert "<script>" not in to_html(hostile) and "&lt;script&gt;" in to_html(hostile)


def test_unable_to_determine_report_does_not_claim_safety():
    r = analyze_text("hi", RULES_ONLY)
    r["identity"], r["consequence"] = {"relationships": []}, assess(r, {})
    r["safety"] = recommend(r, r["consequence"])
    rep = build_report("x", "now", r)
    assert rep["verdict"]["label_text"] == "Unable to determine" and "not treat this as safe" in rep["verdict"]["what_it_means"].lower().replace("do not", "not")


def test_dismissed_link_is_not_suggested_again():
    a, _ = ev("a", FEE1, 0)
    b, _ = ev("b", FEE2, 1)
    assert len(build_chains([a, b])) == 1
    assert build_chains([a, b], dismissed={frozenset(("a", "b"))}) == []


def test_report_has_executive_summary():
    _, r = ev("a", FEE1)
    r["identity"], r["consequence"] = {"relationships": []}, assess(r, {"amounts_inr": [500]})
    r["safety"] = recommend(r, r["consequence"])
    rep = build_report("x", "now", r)
    assert rep["executive_summary"].startswith("Result:") and "First step:" in rep["executive_summary"]
    assert "## Executive summary" in rep["markdown"]
