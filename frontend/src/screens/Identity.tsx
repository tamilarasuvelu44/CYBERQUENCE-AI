"use client";

import { FormEvent, useCallback, useEffect, useState } from "react";
import GraphView from "../components/GraphView";
import Layout from "../components/Layout";
import { api } from "../api";
import { GraphData } from "../types";

interface Trusted { id: string; org: string; kind: string; value: string; note: string }

export default function Identity() {
  const [g, setG] = useState<GraphData | null>(null);
  const [t, setT] = useState<Trusted[]>([]);
  const [org, setOrg] = useState("");
  const [kind, setKind] = useState("domain");
  const [value, setValue] = useState("");
  const [error, setError] = useState("");
  const load = useCallback(() => {
    api<GraphData>("/identity/graph").then(setG).catch((e) => setError(e.message));
    api<Trusted[]>("/identity/trusted").then(setT).catch((e) => setError(e.message));
  }, []);
  useEffect(load, [load]);

  async function add(e: FormEvent) {
    e.preventDefault(); setError("");
    try { await api("/identity/trusted", { method: "POST", body: JSON.stringify({ org, kind, value }) }); setOrg(""); setValue(""); load(); }
    catch (err) { setError(err instanceof Error ? err.message : "Could not add"); }
  }

  return (
    <Layout>
      <h1 className="mb-1 text-2xl font-bold">IdentityGraph</h1>
      <p className="mb-6 text-slate-400">Who messages claim to be from, and which contacts they used. Nothing here is "verified" by this tool: a contact is only compared with what <b>you</b> record below.</p>
      {error && <p role="alert" className="mb-4 text-red-300">{error}</p>}

      <section className="card mb-6"><h2 className="mb-3 text-lg font-semibold">Relationship graph</h2>
        {g ? <GraphView data={g} /> : <p className="text-slate-400">Loading…</p>}
        {g && g.hubs.length > 0 && (<div className="mt-4"><h3 className="font-semibold">Identifiers seen in more than one scan</h3>
          <ul className="mt-1 list-disc pl-5 text-sm text-slate-300">{g.hubs.map((h) => <li key={h.type + h.value}>{h.type} <code className="text-cyan-glow">{h.value}</code>: {h.events} scans</li>)}</ul></div>)}
        {g?.legend && (<details className="mt-4 text-sm text-slate-400"><summary className="cursor-pointer">What the check statuses mean</summary>
          <ul className="mt-2 list-disc pl-5">{Object.entries(g.legend.status).map(([k, v]) => <li key={k}><b>{k.replace(/_/g, " ")}</b>: {v}</li>)}</ul></details>)}
      </section>

      <section className="card space-y-4">
        <h2 className="text-lg font-semibold">My trusted contacts</h2>
        <p className="text-sm text-slate-400">Add contacts you checked yourself through an official channel (for example the website printed on your bank card). If a message claims to be that organisation but uses a different contact of the same kind, it is flagged. This is evidence you supply; the system cannot confirm it.</p>
        <form onSubmit={add} className="grid gap-2 sm:grid-cols-[1fr_auto_2fr_auto]">
          <input className="input" placeholder="Organisation (e.g. hdfc)" aria-label="Organisation" value={org} onChange={(e) => setOrg(e.target.value)} required minLength={2} />
          <select className="input !w-auto" aria-label="Kind" value={kind} onChange={(e) => setKind(e.target.value)}>
            <option value="domain">website</option><option value="phone">phone</option><option value="email">e-mail</option><option value="upi">UPI id</option></select>
          <input className="input" placeholder="Value" aria-label="Value" value={value} onChange={(e) => setValue(e.target.value)} required minLength={3} />
          <button className="btn-primary">Add</button>
        </form>
        <ul className="divide-y divide-white/5 text-sm">{t.map((x) => (
          <li key={x.id} className="flex items-center justify-between py-2"><span><b>{x.org}</b> · {x.kind} · <code className="text-cyan-glow">{x.value}</code></span>
            <button className="btn-ghost !px-3 !py-1" onClick={() => api(`/identity/trusted/${x.id}`, { method: "DELETE" }).then(load)}>Remove</button></li>))}
          {t.length === 0 && <li className="py-2 text-slate-500">None yet.</li>}</ul>
      </section>
    </Layout>
  );
}
