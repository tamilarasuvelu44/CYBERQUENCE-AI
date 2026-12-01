import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import Layout from "../components/Layout";
import { useAuth } from "../auth";
import { api } from "../api";
import { HistoryItem } from "../types";

const phases: [string, string, "done" | "next" | "planned"][] = [
  ["Phase 1", "Foundation, auth, database, UI shell", "done"],
  ["Phase 2", "Text, URL and email detection with explanations", "done"],
  ["Phase 3", "Screenshot, image, PDF and audio analysis", "done"],
  ["Phase 4", "IdentityGraph and ThreatChain", "next"],
  ["Phase 5", "Consequence AI and Evidence Engine", "planned"],
  ["Phase 6", "Safety Action Engine and report export", "planned"],
];
const badge = { done: "bg-emerald-500/15 text-emerald-300", next: "bg-cyan-glow/15 text-cyan-glow", planned: "bg-slate-500/15 text-slate-400" };

export default function Dashboard() {
  const { user } = useAuth();
  const [items, setItems] = useState<HistoryItem[] | null>(null);
  useEffect(() => { api<HistoryItem[]>("/history?limit=200").then(setItems).catch(() => setItems([])); }, []);
  const count = (f: (i: HistoryItem) => boolean) => (items ? items.filter(f).length : "…");

  return (
    <Layout>
      <h1 className="mb-1 text-2xl font-bold">Dashboard</h1>
      <p className="mb-8 text-slate-400">Welcome, {user?.full_name}. Figures below come from your own saved scans (last 200).</p>
      <section className="mb-8 grid gap-5 sm:grid-cols-4">
        {[["Scans run", count(() => true)], ["High risk", count((i) => i.label === "high_risk")],
          ["Suspicious", count((i) => i.label === "suspicious")], ["Unable to determine", count((i) => i.label === "unable_to_determine")]].map(([l, v]) => (
          <div key={l as string} className="card"><p className="text-sm text-slate-400">{l}</p><p className="mt-2 text-3xl font-bold">{v}</p></div>
        ))}
      </section>
      <Link to="/scan" className="btn-primary mb-8">Start a scan</Link>
      <section className="card">
        <h2 className="mb-4 text-lg font-semibold">Build progress</h2>
        <ul className="divide-y divide-white/5">
          {phases.map(([n, d, s]) => (
            <li key={n} className="flex items-center justify-between py-3">
              <span><span className="font-medium">{n}</span> <span className="text-slate-400">— {d}</span></span>
              <span className={`rounded-full px-3 py-1 text-xs font-medium ${badge[s]}`}>{s}</span>
            </li>
          ))}
        </ul>
      </section>
    </Layout>
  );
}
