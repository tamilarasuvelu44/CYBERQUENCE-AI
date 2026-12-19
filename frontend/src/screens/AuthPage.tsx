"use client";

import { FormEvent, useState } from "react";
import { Link, Navigate, useNavigate } from "../routerCompat";
import { useAuth } from "../auth";

export default function AuthPage({ mode }: { mode: "login" | "register" }) {
  const { user, loading, login, register } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [name, setName] = useState("");
  const [password, setPassword] = useState("");
  const [accept, setAccept] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const isRegister = mode === "register";

  if (loading) {
    return <main className="flex min-h-screen items-center justify-center px-4 text-sm text-muted-foreground" role="status">Checking your session…</main>;
  }
  if (user) return <Navigate to="/dashboard" replace />;

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setError("");
    setBusy(true);
    try {
      if (isRegister) await register(email, name, password, accept);
      else await login(email, password);
      navigate("/dashboard");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="flex min-h-screen items-center justify-center px-4">
      <form onSubmit={onSubmit} className="card w-full max-w-md animate-fadeUp space-y-4">
        <Link to="/" className="text-sm text-cyan-glow">← Back</Link>
        <h1 className="text-2xl font-bold">{isRegister ? "Create your account" : "Welcome back"}</h1>

        {isRegister && (
          <div>
            <label htmlFor="name" className="mb-1 block text-sm text-slate-400">Full name</label>
            <input id="name" className="input" value={name} onChange={(e) => setName(e.target.value)} required minLength={2} />
          </div>
        )}
        <div>
          <label htmlFor="email" className="mb-1 block text-sm text-slate-400">Email</label>
          <input id="email" type="email" className="input" value={email} onChange={(e) => setEmail(e.target.value)} required autoComplete="email" />
        </div>
        <div>
          <label htmlFor="password" className="mb-1 block text-sm text-slate-400">Password</label>
          <input id="password" type="password" className="input" value={password} onChange={(e) => setPassword(e.target.value)}
            required minLength={isRegister ? 10 : 1} autoComplete={isRegister ? "new-password" : "current-password"} />
          {isRegister && <p className="mt-1 text-xs text-slate-500">At least 10 characters, with letters and digits.</p>}
        </div>

        {isRegister && (
          <label className="flex items-start gap-2 text-sm text-slate-400">
            <input type="checkbox" checked={accept} onChange={(e) => setAccept(e.target.checked)} className="mt-1" />
            I understand CYBERQUENCE AI only analyses content I explicitly submit, and I can delete my data at any time.
          </label>
        )}

        {error && <p role="alert" className="rounded-lg bg-red-500/10 p-3 text-sm text-red-300">{error}</p>}

        <button className="btn-primary w-full" disabled={busy || (isRegister && !accept)}>
          {busy ? "Please wait…" : isRegister ? "Create account" : "Log in"}
        </button>
        <p className="text-center text-sm text-slate-400">
          {isRegister ? <>Already registered? <Link to="/login" className="text-cyan-glow">Log in</Link></>
            : <>New here? <Link to="/register" className="text-cyan-glow">Create an account</Link></>}
        </p>
      </form>
    </main>
  );
}
