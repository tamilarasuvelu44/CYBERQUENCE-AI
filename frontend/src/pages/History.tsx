import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import Layout from "../components/Layout";
import { api } from "../api";
import { HistoryItem, LABELS } from "../types";

const PAGE = 20;

export default function History() {
  const [items, setItems] = useState<HistoryItem[] | null>(null);
  const [label, setLabel] = useState("");
  const [kind, setKind] = useState("");
  const [q, setQ] = useState("");
  const [query, setQuery] = useState("");
  const [offset, setOffset] = useState(0);
  const [error, setError] = useState("");

  const load = useCallback(() => {
    const p = new URLSearchParams({ limit: String(PAGE), offset: String(offset) });
    if (label) p.set("label", label);
    if (kind) p.set("kind", kind);
    if (query) p.set("q", query);
    api<HistoryItem[]>(`/history?${p}`).then(setItems).catch((e) => setError(e.message));
  }, [label, kind, query, offset]);
  useEffect(load, [load]);

  async function remove(id: string) {
    if (!confirm("Delete this scan permanently? Linked identifiers and chains are updated.")) return;
    await api(`/history/${id}`, { method: "DELETE" });
    load();
  }

  return (
    <Layout>
      <h1 className="mb-4 text-2xl font-bold">Report history</h1>
      <form className="mb-6 flex flex-wrap gap-2" onSubmit={(e) => { e.preventDefault(); setOffset(0); setQuery(q); }}>
        <input className="input !w-auto flex-1" placeholder="Search previews…" aria-label="Search" value={q} onChange={(e) => setQ(e.target.value)} />
        <select aria-label="Result" className="input !w-auto" value={label} onChange={(e) => { setOffset(0); setLabel(e.target.value); }}>
          <option value="">All results</option>{Object.entries(LABELS).map(([k, v]) => <option key={k} value={k}>{v.text}</option>)}</select>
        <select aria-label="Type" className="input !w-auto" value={kind} onChange={(e) => { setOffset(0); setKind(e.target.value); }}>
          <option value="">All types</option>{["text", "url", "email", "image", "pdf", "document", "audio"].map((k) => <option key={k} value={k}>{k}</option>)}</select>
        <button className="btn-primary !py-2">Search</button>
      </form>
      {error && <p role="alert" className="mb-4 text-red-300">{error}</p>}
      {items === null ? <p className="text-slate-400">Loading…</p> : items.length === 0 ? (
        <p className="card text-slate-400">No scans match. Run one from the Scanner (and make sure history saving is on in Privacy).</p>
      ) : (
        <ul className="mb-6 space-y-2">{items.map((it) => (
          <li key={it.id} className="card flex items-center justify-between gap-3 !p-4">
            <Link to={`/reports/${it.id}`} className="min-w-0 flex-1">
              <span className={`mr-2 rounded-full border px-2 py-0.5 text-xs ${LABELS[it.label].cls}`}>{LABELS[it.label].text}</span>
              <span className="text-xs uppercase text-slate-500">{it.kind}</span>
              <span className="mt-1 block truncate text-sm text-slate-300">{it.input_preview}</span>
              <span className="text-xs text-slate-500">{new Date(it.created_at).toLocaleString()}</span>
            </Link>
            <button className="btn-ghost !px-3 !py-1.5 text-sm" onClick={() => remove(it.id)}>Delete</button>
          </li>))}</ul>
      )}
      <div className="flex gap-2">
        <button className="btn-ghost !py-1.5" disabled={offset === 0} onClick={() => setOffset(Math.max(0, offset - PAGE))}>Previous</button>
        <button className="btn-ghost !py-1.5" disabled={!items || items.length < PAGE} onClick={() => setOffset(offset + PAGE)}>Next</button>
      </div>
    </Layout>
  );
}
