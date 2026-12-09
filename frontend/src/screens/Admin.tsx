"use client";

import { useEffect, useState } from "react";
import { Navigate } from "../routerCompat";
import Layout from "../components/Layout";
import { useAuth } from "../auth";
import { api } from "../api";

interface Row { method: string; precision: number; recall: number; f1: number; false_positive_rate: number; false_negative_rate: number; auc: number; brier: number }
interface System {
  environment: string; database: { ok: boolean; driver: string }; ml_model_loaded: boolean; model_version: string;
  ocr_installed: boolean; speech_installed: boolean; document_installed: boolean; secure_cookies: boolean;
  integrations: { threat_intel: { available: boolean; note: string }; cloud_inference: { available: boolean; note: string; active_backend: string } };
  evaluation: { rules_only: Row; ml_only: Row; hybrid: Row; data: string; split: string; n: number } | null;
}
interface Stats { users: number; analyses: number; by_label: Record<string, number>; by_kind: Record<string, number> }
interface AuditRow { id: string; event: string; user_id: number | null; detail: string; created_at: string }

const Dot = ({ ok }: { ok: boolean }) => <span className={`mr-2 inline-block h-2.5 w-2.5 rounded-full ${ok ? "bg-emerald-400" : "bg-red-400"}`} aria-hidden />;

export default function Admin() {
  const { user } = useAuth();
  const [sys, setSys] = useState<System | null>(null);
  const [stats, setStats] = useState<Stats | null>(null);
  const [audit, setAudit] = useState<AuditRow[]>([]);
  const [error, setError] = useState("");

  useEffect(() => {
    if (user?.role !== "admin") return;
    Promise.all([api<System>("/admin/system"), api<Stats>("/admin/stats"), api<AuditRow[]>("/admin/audit?limit=50")])
      .then(([a, b, c]) => { setSys(a); setStats(b); setAudit(c); })
      .catch((e) => setError(e.message));
  }, [user]);

  if (user?.role !== "admin") return <Navigate to="/dashboard" replace />;

  return (
    <Layout>
      <h1 className="mb-1 text-2xl font-bold">Admin</h1>
      <p className="mb-6 text-slate-400">Counts and system state only. Admins cannot read users' scan content.</p>
      {error && <p role="alert" className="mb-4 text-red-300">{error}</p>}

      {stats && (
        <section className="mb-6 grid gap-4 sm:grid-cols-4">
          <div className="card"><p className="text-sm text-slate-400">Users</p><p className="text-3xl font-bold">{stats.users}</p></div>
          <div className="card"><p className="text-sm text-slate-400">Saved scans</p><p className="text-3xl font-bold">{stats.analyses}</p></div>
          <div className="card sm:col-span-2 text-sm text-slate-300">
            {Object.entries(stats.by_label).map(([k, v]) => <p key={k}>{k.replace(/_/g, " ")}: <b>{v}</b></p>)}
            {Object.keys(stats.by_label).length === 0 && <p className="text-slate-500">No scans yet.</p>}
          </div>
        </section>
      )}

      {sys && (
        <section className="card mb-6 text-sm">
          <h2 className="mb-3 font-semibold">System status</h2>
          <ul className="space-y-1">
            <li><Dot ok={sys.database.ok} />Database ({sys.database.driver})</li>
            <li><Dot ok={sys.ml_model_loaded} />ML model ({sys.model_version})</li>
            <li><Dot ok={sys.ocr_installed} />OCR engine installed</li>
            <li><Dot ok={sys.speech_installed} />Speech-to-text installed</li>
            <li><Dot ok={sys.document_installed} />DOCX support installed</li>
            <li><Dot ok={sys.secure_cookies} />Secure cookies ({sys.environment})</li>
            <li><Dot ok={sys.integrations.threat_intel.available} />External threat intelligence: {sys.integrations.threat_intel.available ? "configured" : "not configured"} <span className="text-xs text-slate-500">({sys.integrations.threat_intel.note})</span></li>
            <li><Dot ok={sys.integrations.cloud_inference.available} />Cloud inference: {sys.integrations.cloud_inference.available ? "configured" : "not configured"} <span className="text-xs text-slate-500">(active: {sys.integrations.cloud_inference.active_backend})</span></li>
          </ul>
        </section>
      )}

      {sys && (
        <section className="card mb-6 overflow-x-auto">
          <h2 className="mb-1 font-semibold">Model evaluation</h2>
          {sys.evaluation ? (
            <>
              <p className="mb-3 text-xs text-amber-300">{sys.evaluation.data}. Split: {sys.evaluation.split}, n={sys.evaluation.n}.</p>
              <table className="w-full text-left text-sm">
                <thead className="text-slate-400"><tr><th className="py-1">Method</th><th>Prec</th><th>Rec</th><th>F1</th><th>FPR</th><th>FNR</th><th>AUC</th><th>Brier</th></tr></thead>
                <tbody>
                  {[sys.evaluation.rules_only, sys.evaluation.ml_only, sys.evaluation.hybrid].map((r) => (
                    <tr key={r.method} className="border-t border-white/5"><td className="py-1 pr-3">{r.method}</td>
                      {[r.precision, r.recall, r.f1, r.false_positive_rate, r.false_negative_rate, r.auc, r.brier].map((v, i) => <td key={i}>{v.toFixed(2)}</td>)}</tr>
                  ))}
                </tbody>
              </table>
            </>
          ) : <p className="text-sm text-slate-500">No evaluation file yet. Run <code>python -m ml.evaluate</code> in the backend folder.</p>}
        </section>
      )}

      <section className="card overflow-x-auto">
        <h2 className="mb-3 font-semibold">Recent audit events</h2>
        <table className="w-full text-left text-xs">
          <thead className="text-slate-400"><tr><th className="py-1">Time</th><th>Event</th><th>User</th><th>Detail</th></tr></thead>
          <tbody>{audit.map((a) => (
            <tr key={a.id} className="border-t border-white/5"><td className="py-1 pr-3">{new Date(a.created_at).toLocaleString()}</td><td>{a.event}</td><td>{a.user_id ?? "–"}</td><td>{a.detail}</td></tr>
          ))}</tbody>
        </table>
      </section>
    </Layout>
  );
}
