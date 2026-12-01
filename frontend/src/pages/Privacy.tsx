import { FormEvent, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import Layout from "../components/Layout";
import { useAuth } from "../auth";
import { api, download } from "../api";

interface Settings { retention_days: number; save_history: boolean; retention_options: number[] }

export default function Privacy() {
  const { user, logout } = useAuth();
  const [name, setName] = useState(user?.full_name ?? "");
  const [cur, setCur] = useState("");
  const [nw, setNw] = useState("");
  const navigate = useNavigate();
  const [s, setS] = useState<Settings | null>(null);
  const [msg, setMsg] = useState("");
  const [error, setError] = useState("");
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");

  useEffect(() => { api<Settings>("/privacy").then(setS).catch((e) => setError(e.message)); }, []);

  async function save(e: FormEvent) {
    e.preventDefault();
    if (!s) return;
    setError(""); setMsg("");
    try {
      setS(await api<Settings>("/privacy", { method: "PUT", body: JSON.stringify({ retention_days: s.retention_days, save_history: s.save_history }) }));
      setMsg("Saved. Older scans are removed automatically at the new limit.");
    } catch (err) { setError(err instanceof Error ? err.message : "Could not save"); }
  }
  async function saveName(e: FormEvent) {
    e.preventDefault(); setError(""); setMsg("");
    try { await api("/account/profile", { method: "PUT", body: JSON.stringify({ full_name: name }) }); setMsg("Name updated (refresh to see it in the header)."); }
    catch (err) { setError(err instanceof Error ? err.message : "Could not update"); }
  }
  async function changePw(e: FormEvent) {
    e.preventDefault(); setError(""); setMsg("");
    try { await api("/account/password", { method: "POST", body: JSON.stringify({ current_password: cur, new_password: nw }) }); setCur(""); setNw(""); setMsg("Password changed."); }
    catch (err) { setError(err instanceof Error ? err.message : "Could not change password"); }
  }
  async function remove(e: FormEvent) {
    e.preventDefault();
    setError("");
    try {
      await api("/privacy/delete-account", { method: "POST", body: JSON.stringify({ password, confirm }) });
      logout(); navigate("/");
    } catch (err) { setError(err instanceof Error ? err.message : "Could not delete"); }
  }

  return (
    <Layout>
      <h1 className="mb-1 text-2xl font-bold">Privacy &amp; data</h1>
      <p className="mb-6 text-slate-400">You control what is kept. Uploaded files are never stored.</p>
      {error && <p role="alert" className="mb-4 rounded-lg bg-red-500/10 p-3 text-sm text-red-300">{error}</p>}
      {msg && <p className="mb-4 rounded-lg bg-emerald-500/10 p-3 text-sm text-emerald-300">{msg}</p>}

      {s && (
        <form onSubmit={save} className="card mb-6 space-y-4">
          <h2 className="font-semibold">Scan history</h2>
          <label className="flex items-start gap-2 text-sm text-slate-300">
            <input type="checkbox" className="mt-1" checked={s.save_history} onChange={(e) => setS({ ...s, save_history: e.target.checked })} />
            Save my scan results (a short preview and the explanation). Turn off to see results without any record being kept.
          </label>
          <div>
            <label htmlFor="ret" className="mb-1 block text-sm text-slate-400">Delete saved scans automatically after</label>
            <select id="ret" className="input !w-auto" value={s.retention_days} onChange={(e) => setS({ ...s, retention_days: Number(e.target.value) })}>
              {s.retention_options.map((d) => <option key={d} value={d}>{d} days</option>)}
            </select>
          </div>
          <button className="btn-primary">Save settings</button>
        </form>
      )}

      <form onSubmit={saveName} className="card mb-6 space-y-3">
        <h2 className="font-semibold">Profile</h2>
        <p className="text-sm text-slate-400">Signed in as {user?.email}</p>
        <input className="input" aria-label="Full name" value={name} onChange={(e) => setName(e.target.value)} required minLength={2} />
        <button className="btn-ghost">Update name</button>
      </form>
      <form onSubmit={changePw} className="card mb-6 space-y-3">
        <h2 className="font-semibold">Security: change password</h2>
        <input type="password" className="input" placeholder="Current password" aria-label="Current password" value={cur} onChange={(e) => setCur(e.target.value)} required autoComplete="current-password" />
        <input type="password" className="input" placeholder="New password (10+ characters, letters and digits)" aria-label="New password" value={nw} onChange={(e) => setNw(e.target.value)} required minLength={10} autoComplete="new-password" />
        <button className="btn-ghost">Change password</button>
      </form>

      <section className="card mb-6 space-y-3">
        <h2 className="font-semibold">Download my data</h2>
        <p className="text-sm text-slate-400">Everything stored about you (account, settings, saved scans, your own security events) as a JSON file.</p>
        <button className="btn-ghost" onClick={() => download("/privacy/export", "cyberquence-export.json").catch((e) => setError(e.message))}>Download export</button>
      </section>

      <form onSubmit={remove} className="card space-y-3 border-red-500/30">
        <h2 className="font-semibold text-red-300">Delete my account</h2>
        <p className="text-sm text-slate-400">Permanently deletes your account and all saved scans. This cannot be undone.</p>
        <input type="password" className="input" placeholder="Your password" aria-label="Password" value={password} onChange={(e) => setPassword(e.target.value)} required />
        <input className="input" placeholder='Type DELETE to confirm' aria-label="Type DELETE" value={confirm} onChange={(e) => setConfirm(e.target.value)} required />
        <button className="btn-ghost !border-red-500/50 !text-red-300" disabled={confirm !== "DELETE" || !password}>Delete permanently</button>
      </form>
    </Layout>
  );
}
