"use client";

import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "../routerCompat";
import GraphView from "../components/GraphView";
import Layout from "../components/Layout";
import { ConsequenceBlock, SafetyBlock } from "../components/Sections";
import { api } from "../api";
import { Chain, Consequence, GraphData, LABELS, Safety } from "../types";

interface Detail { chain: Chain; graph: GraphData; consequence: Consequence; safety: Safety; comparison: { individual_max_score: number; connected_score: number; note: string } }

export default function ChainDetail() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [d, setD] = useState<Detail | null>(null);
  const [error, setError] = useState("");
  useEffect(() => { api<Detail>(`/threatchain/${id}`).then(setD).catch((e) => setError(e.message)); }, [id]);
  if (error) return <Layout><p role="alert" className="text-red-300">{error}</p><Link to="/chains" className="text-cyan-glow">Back</Link></Layout>;
  if (!d) return <Layout><p className="text-slate-400">Loading…</p></Layout>;
  const c = d.chain;
  return (
    <Layout>
      <Link to="/chains" className="text-sm text-cyan-glow">← All chains</Link>
      <h1 className="mb-1 mt-2 text-2xl font-bold">Investigation: {c.status.replace(/_/g, " ")}</h1>
      <p className="mb-6 text-sm text-slate-400">{c.caveat}</p>

      <section className="card mb-6 grid gap-4 sm:grid-cols-2">
        <div><p className="text-sm text-slate-400">Analysed one by one</p><p className="text-3xl font-bold">{d.comparison.individual_max_score.toFixed(2)}</p><p className="text-xs text-slate-500">highest single-scan score</p></div>
        <div><p className="text-sm text-slate-400">Analysed together</p><p className="text-3xl font-bold text-cyan-glow">{d.comparison.connected_score.toFixed(2)}</p><p className="text-xs text-slate-500">{d.comparison.note}</p></div>
      </section>

      <section className="card mb-6"><h2 className="mb-3 text-lg font-semibold">Why these scans are connected</h2>
        <ul className="space-y-2 text-sm">{c.links.map((l, i) => (
          <li key={i} className="rounded-lg border border-white/10 p-3"><span className="mr-2 text-xs uppercase text-slate-500">{l.strength}</span>{l.reasons.join(" ")}
            <button className="btn-ghost ml-3 !px-3 !py-1 text-xs" onClick={() => api("/threatchain/dismiss", { method: "POST", body: JSON.stringify({ event_a: l.a, event_b: l.b }) })
              .then(() => navigate("/chains")).catch((e) => setError(e.message))}>Not related</button></li>))}</ul>
        <p className="mt-2 text-xs text-slate-500">Reviewed a suggestion and disagree? "Not related" removes it and it will not be suggested again.</p></section>

      <section className="card mb-6"><h2 className="mb-3 text-lg font-semibold">Timeline</h2>
        <ol className="space-y-2 text-sm">{c.events.map((e) => (
          <li key={e.id} className="flex flex-wrap items-center gap-2"><span className="text-xs text-slate-500">{new Date(e.created_at).toLocaleString()}</span>
            <span className={`rounded-full border px-2 py-0.5 text-xs ${LABELS[e.label as keyof typeof LABELS].cls}`}>{LABELS[e.label as keyof typeof LABELS].text}</span>
            <Link to={`/reports/${e.id}`} className="truncate text-cyan-glow underline">{e.preview}</Link></li>))}</ol></section>

      <section className="card mb-6"><h2 className="mb-3 text-lg font-semibold">Relationship graph</h2><GraphView data={d.graph} /></section>
      <div className="mb-6"><ConsequenceBlock c={d.consequence} /></div>
      <SafetyBlock s={d.safety} />
    </Layout>
  );
}
