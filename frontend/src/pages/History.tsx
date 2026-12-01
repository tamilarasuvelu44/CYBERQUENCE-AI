import { useCallback, useEffect, useState } from "react";
import Layout from "../components/Layout";
import ResultCard from "../components/ResultCard";
import { api } from "../api";
import { Analysis, HistoryItem, LABELS } from "../types";

export default function History() {
  const [items, setItems] = useState<HistoryItem[] | null>(null);
  const [label, setLabel] = useState("");
  const [open, setOpen] = useState<Analysis | null>(null);
  const [error, setError] = useState("");

  const load = useCallback(() => {
    api<HistoryItem[]>(`/history${label ? `?label=${label}` : ""}`).then(setItems).catch((e) => setError(e.message));
  }, [label]);
  useEffect(load, [load]);

  async function remove(id: string) {
    if (!confirm("Delete this scan permanently?")) return;
    await api(`/history/${id}`, { method: "DELETE" });
    if (open?.id === id) setOpen(null);
    load();
  }

  return (
    <Layout>
      <div className="mb-6 flex flex-wrap items-end justify-between gap-3">
        <h1 className="text-2xl font-bold">Threat history</h1>
        <select aria-label="Filter by result" className="input !w-auto" value={label} onChange={(e) => setLabel(e.target.value)}>
          <option value="">All results</option>
          {Object.entries(LABELS).map(([k, v]) => <option key={k} value={k}>{v.text}</option>)}
        </select>
      </div>
      {error && <p role="alert" className="mb-4 text-red-300">{error}</p>}
      {items === null ? <p className="text-slate-400">Loading…</p> : items.length === 0 ? (
        <p className="card text-slate-400">No scans yet. Run one from the Scanner.</p>
      ) : (
        <ul className="mb-6 space-y-2">
          {items.map((it) => (
            <li key={it.id} className="card flex items-center justify-between gap-3 !p-4">
              <button className="min-w-0 flex-1 text-left" onClick={() => api<Analysis>(`/history/${it.id}`).then(setOpen)}>
                <span className={`mr-2 rounded-full border px-2 py-0.5 text-xs ${LABELS[it.label].cls}`}>{LABELS[it.label].text}</span>
                <span className="text-xs uppercase text-slate-500">{it.kind}</span>
                <span className="mt-1 block truncate text-sm text-slate-300">{it.input_preview}</span>
                <span className="text-xs text-slate-500">{new Date(it.created_at).toLocaleString()}</span>
              </button>
              <button className="btn-ghost !px-3 !py-1.5 text-sm" onClick={() => remove(it.id)}>Delete</button>
            </li>
          ))}
        </ul>
      )}
      {open && <ResultCard r={open.result} />}
    </Layout>
  );
}
