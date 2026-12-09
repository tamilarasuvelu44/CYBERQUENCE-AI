"use client";

import { useEffect, useState } from "react";
import { Link, useParams } from "../routerCompat";
import Layout from "../components/Layout";
import { ConsequenceBlock, SafetyBlock } from "../components/Sections";
import { api, download } from "../api";
import { LABELS, Report as R } from "../types";

const GROUPS: [string, string, string][] = [
  ["fact", "Observed facts", "Literally present in what you submitted."],
  ["claim", "Claims made by the sender (unverified)", "What the content says about who it is from."],
  ["inference", "Inferences", "Interpretation of the facts, not proven."],
];

export default function Report() {
  const { id } = useParams();
  const [r, setR] = useState<R | null>(null);
  const [error, setError] = useState("");
  useEffect(() => { api<R>(`/reports/${id}`).then(setR).catch((e) => setError(e.message)); }, [id]);

  if (error) return <Layout><p role="alert" className="text-red-300">{error}</p></Layout>;
  if (!r) return <Layout><p className="text-slate-400">Loading…</p></Layout>;
  const l = LABELS[r.verdict.label];
  return (
    <Layout>
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-2xl font-bold">Evidence report</h1>
        <div className="flex gap-2">
          <button className="btn-ghost !py-1.5" onClick={() => download(`/reports/${id}/export?format=md`, "cyberquence-report.md").catch((e) => setError(e.message))}>Download .md</button>
          <button className="btn-ghost !py-1.5" onClick={() => download(`/reports/${id}/export?format=html`, "cyberquence-report.html").catch((e) => setError(e.message))}>Download .html (print to PDF)</button>
        </div>
      </div>

      <section className="card mb-6 space-y-3">
        <span className={`inline-block rounded-full border px-4 py-1.5 text-sm font-semibold ${l.cls}`}>{l.text}{r.verdict.risk_score !== null && ` · ${Math.round(r.verdict.risk_score * 100)}%`}</span>
        <p>{r.verdict.summary}</p>
        <p className="text-sm text-slate-300"><b>What this means:</b> {r.verdict.what_it_means}</p>
        {r.chain && (
          <p className="rounded-lg bg-violet-glow/10 p-3 text-sm">Part of a chain of {r.chain.event_ids.length} linked scans ({r.chain.status.replace(/_/g, " ")}).{" "}
            <Link to={`/chains/${r.chain.id}`} className="text-cyan-glow underline">Open investigation</Link></p>
        )}
      </section>

      {GROUPS.map(([t, title, sub]) => {
        const items = r.findings.filter((f) => f.type === t);
        return items.length === 0 ? null : (
          <section key={t} className="card mb-6">
            <h2 className="text-lg font-semibold">{title}</h2><p className="mb-3 text-xs text-slate-500">{sub}</p>
            <ul className="space-y-2">{items.map((f, i) => (
              <li key={i} className="rounded-lg border border-white/10 p-3 text-sm">{f.statement}
                {f.evidence && <code className="mt-1 block break-all text-xs text-cyan-glow">{f.evidence}</code>}</li>))}</ul>
          </section>
        );
      })}

      {r.identity.relationships.length > 0 && (
        <section className="card mb-6"><h2 className="mb-2 text-lg font-semibold">Identity checks</h2>
          <ul className="space-y-2 text-sm">{r.identity.relationships.map((x, i) => (
            <li key={i}><b>{x.org}</b> ↔ {x.contact_type} <code className="text-cyan-glow">{x.contact}</code>: <b>{x.status.replace(/_/g, " ")}</b>
              <span className="block text-xs text-slate-500">{x.basis}</span></li>))}</ul></section>
      )}

      {r.consequence && <div className="mb-6"><ConsequenceBlock c={r.consequence} /></div>}

      <section className="card mb-6 space-y-2">
        <h2 className="text-lg font-semibold">Confidence and uncertainty</h2>
        <p className="text-sm">Confidence: <b>{r.uncertainty.confidence}</b>. <span className="text-slate-400">{r.uncertainty.confidence_basis}</span></p>
        <p className="text-sm text-slate-400">Signals: {r.uncertainty.signals}</p>
        {r.uncertainty.notes.map((n) => <p key={n} className="rounded-lg bg-amber-500/10 p-2 text-sm text-amber-200">{n}</p>)}
        <h3 className="pt-2 font-semibold">Assumptions</h3>
        <ul className="list-disc pl-5 text-sm text-slate-300">{r.assumptions.map((a) => <li key={a}>{a}</li>)}</ul>
        <h3 className="pt-2 font-semibold">What is missing</h3>
        <ul className="list-disc pl-5 text-sm text-slate-400">{r.missing_evidence.map((a) => <li key={a}>{a}</li>)}</ul>
      </section>

      {r.safety && <div className="mb-6"><SafetyBlock s={r.safety} /></div>}
      <p className="text-xs text-slate-500">{r.limitations.join(" ")} Engine: {r.engine}.</p>
    </Layout>
  );
}
