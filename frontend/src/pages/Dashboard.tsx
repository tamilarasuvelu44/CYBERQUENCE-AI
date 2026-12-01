import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import Layout from "../components/Layout";
import { useAuth } from "../auth";
import { api } from "../api";
import { LABELS, ScanResult } from "../types";

interface Dash {
  total_scans: number; by_label: Record<string, number>; daily: { date: string; scans: number }[]; entities: number; chains: number;
  likely_coordinated: number; history_saved: boolean;
  recent_flagged: { id: string; kind: string; label: ScanResult["label"]; preview: string; created_at: string }[];
}

export default function Dashboard() {
  const { user } = useAuth();
  const [d, setD] = useState<Dash | null>(null);
  const [error, setError] = useState("");
  useEffect(() => { api<Dash>("/dashboard").then(setD).catch((e) => setError(e.message)); }, []);
  const n = (v?: number) => (d ? v ?? 0 : "…");

  return (
    <Layout>
      <h1 className="mb-1 text-2xl font-bold">Dashboard</h1>
      <p className="mb-6 text-slate-400">Welcome, {user?.full_name}. Every figure comes from your own saved scans.</p>
      {error && <p role="alert" className="mb-4 text-red-300">{error}</p>}
      {d && !d.history_saved && <p className="mb-4 rounded-lg bg-amber-500/10 p-3 text-sm text-amber-200">History saving is off, so new scans are not counted here. Change it in Privacy.</p>}

      <section className="mb-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
        {[["Saved scans", d?.total_scans], ["High risk", d?.by_label.high_risk], ["Suspicious", d?.by_label.suspicious], ["Linked chains", d?.chains], ["Identifiers seen", d?.entities]].map(([l, v]) => (
          <div key={l as string} className="card !p-4"><p className="text-sm text-slate-400">{l}</p><p className="mt-1 text-3xl font-bold">{n(v as number | undefined)}</p></div>))}
      </section>
      {d && d.likely_coordinated > 0 && (
        <p className="mb-6 rounded-lg bg-red-500/10 p-3 text-sm text-red-200">{d.likely_coordinated} chain(s) of your scans share the same contact details. <Link to="/chains" className="underline">Investigate</Link></p>)}

      <section className="card mb-6"><h2 className="mb-3 text-lg font-semibold">Scans in the last 14 days</h2>
        {d && d.total_scans === 0 ? <p className="text-sm text-slate-500">No scans yet. <Link to="/scan" className="text-cyan-glow underline">Run your first scan</Link>.</p> : (
          <div className="h-56" role="img" aria-label="Bar chart of scans per day"><ResponsiveContainer width="100%" height="100%">
            <BarChart data={d?.daily ?? []}><CartesianGrid stroke="#ffffff10" /><XAxis dataKey="date" tickFormatter={(v: string) => v.slice(5)} stroke="#94a3b8" fontSize={11} />
              <YAxis allowDecimals={false} stroke="#94a3b8" fontSize={11} /><Tooltip contentStyle={{ background: "#0a1128", border: "1px solid #ffffff20" }} /><Bar dataKey="scans" fill="#22d3ee" radius={[4, 4, 0, 0]} /></BarChart>
          </ResponsiveContainer></div>)}
      </section>

      <section className="card mb-6"><h2 className="mb-3 text-lg font-semibold">Recent flagged scans</h2>
        {d && d.recent_flagged.length === 0 ? <p className="text-sm text-slate-500">Nothing flagged.</p> : (
          <ul className="space-y-2">{d?.recent_flagged.map((r) => (
            <li key={r.id}><Link to={`/reports/${r.id}`} className="flex items-center gap-2 text-sm hover:text-cyan-glow">
              <span className={`rounded-full border px-2 py-0.5 text-xs ${LABELS[r.label].cls}`}>{LABELS[r.label].text}</span>
              <span className="truncate">{r.preview}</span></Link></li>))}</ul>)}
      </section>
      <Link to="/scan" className="btn-primary">Start a scan</Link>
    </Layout>
  );
}
