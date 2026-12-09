"use client";

import { useEffect, useState } from "react";
import { Link } from "../routerCompat";
import Layout from "../components/Layout";
import { api } from "../api";

interface Row { id: string; status: string; size: number; individual_max_score: number; connected_score: number; span_days: number; channels: string[]; shared_identifiers: { type: string; value: string }[] }

export default function Chains() {
  const [rows, setRows] = useState<Row[] | null>(null);
  const [error, setError] = useState("");
  useEffect(() => { api<Row[]>("/threatchain").then(setRows).catch((e) => setError(e.message)); }, []);
  return (
    <Layout>
      <h1 className="mb-1 text-2xl font-bold">ThreatChain</h1>
      <p className="mb-6 text-slate-400">Scans of yours that share a phone number, UPI id, e-mail or domain. Only your own saved scans are ever compared.</p>
      {error && <p role="alert" className="text-red-300">{error}</p>}
      {rows === null ? <p className="text-slate-400">Loading…</p> : rows.length === 0 ? (
        <p className="card text-slate-400">No chains yet. A chain appears when at least one flagged scan shares an identifier with another scan.</p>
      ) : (
        <ul className="space-y-3">{rows.map((c) => (
          <li key={c.id}><Link to={`/chains/${c.id}`} className="card block transition hover:border-cyan-glow/40">
            <div className="flex flex-wrap justify-between gap-2"><b>{c.size} linked scans</b>
              <span className={c.status === "likely_coordinated" ? "text-red-300" : "text-amber-300"}>{c.status.replace(/_/g, " ")}</span></div>
            <p className="mt-1 text-sm text-slate-400">Individual max {c.individual_max_score.toFixed(2)} → connected {c.connected_score.toFixed(2)} · {c.span_days} day(s) · {c.channels.join(", ")}</p>
            <p className="mt-1 text-xs text-slate-500">Shared: {c.shared_identifiers.map((s) => `${s.type} ${s.value}`).join("; ") || "pattern similarity only"}</p>
          </Link></li>))}</ul>
      )}
    </Layout>
  );
}
