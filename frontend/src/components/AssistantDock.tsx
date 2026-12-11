"use client";

import { FormEvent, useEffect, useRef, useState } from "react";
import { api } from "../api";
import { useAuth } from "../auth";
import "./AssistantDock.css";

type Message = { role: "user" | "assistant"; content: string };
type Consent = { granted: boolean };
type ScanContext = { label: string; risk_score: number | null; summary: string; evidence: string[]; recommendations: string[] };

export function AssistantDock() {
  const { user, loading } = useAuth();
  const [open, setOpen] = useState(false);
  const [consent, setConsent] = useState<boolean | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [draft, setDraft] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [provider, setProvider] = useState("");
  const [scanContext, setScanContext] = useState<ScanContext | null>(null);
  const end = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!user) { setConsent(false); return; }
    let active = true;
    api<Consent>("/privacy/consent/cloud-ai")
      .then((v) => active && setConsent(v.granted))
      .catch((e: unknown) => active && setError(e instanceof Error ? e.message : "Could not load consent."));
    return () => { active = false; };
  }, [user]);
  useEffect(() => { if (open) end.current?.scrollIntoView({ behavior: "smooth" }); }, [open, messages, busy]);
  useEffect(() => {
    const receive = (event: Event) => setScanContext((event as CustomEvent<ScanContext>).detail);
    window.addEventListener("cyberquence:scan-context", receive);
    return () => window.removeEventListener("cyberquence:scan-context", receive);
  }, []);

  async function setCloudConsent(granted: boolean) {
    setError("");
    try {
      const result = await api<Consent>("/privacy/consent/cloud-ai", { method: "PUT", body: JSON.stringify({ granted }) });
      setConsent(result.granted);
    } catch (e) { setError(e instanceof Error ? e.message : "Could not save consent."); }
  }

  async function send(event: FormEvent) {
    event.preventDefault();
    const content = draft.trim();
    if (!user || !consent || busy || !content) return;
    const next = [...messages, { role: "user" as const, content }].slice(-10);
    setMessages(next); setDraft(""); setBusy(true); setError("");
    try {
      const result = await api<{ reply: string; model: string; fallback?: boolean }>("/assistant/chat", { method: "POST", body: JSON.stringify({ messages: next, scan_context: scanContext }) });
      const assistantMessage: Message = { role: "assistant", content: result.reply };
      setMessages((current) => [...current, assistantMessage].slice(-20));
      setProvider(result.fallback ? `Rule-based fallback · ${result.model}` : result.model);
    } catch (e) {
      setMessages((current) => current.filter((m, i) => !(i === current.length - 1 && m.role === "user")));
      setDraft(content); setError(e instanceof Error ? e.message : "Assistant request failed.");
    } finally { setBusy(false); }
  }

  return <>
    {open && <section className="assistant-dock" aria-label="CYBERQUENCE AI assistant">
      <header><div><strong>CYBERQUENCE AI</strong><small>Cybersecurity assistant</small></div>
        <button type="button" aria-label="Clear conversation" title="Clear conversation" onClick={() => { setMessages([]); setError(""); setProvider(""); }} disabled={busy}>↺</button>
        <button type="button" aria-label="Close assistant" onClick={() => setOpen(false)}>×</button></header>
      <div className="assistant-dock-body" aria-live="polite">
        {!user && !loading && <p className="assistant-dock-note">Sign in to ask the assistant. Your conversation is kept only for this session.</p>}
        {user && consent === false && <div className="assistant-dock-note"><p>To generate replies, your messages are sent to Cloudflare Workers AI. Chat is not saved by CYBERQUENCE.</p><button type="button" onClick={() => void setCloudConsent(true)}>Agree and enable AI</button></div>}
        {messages.length === 0 && user && consent && <p className="assistant-dock-note">Ask about phishing, suspicious links, scams, or a scan report.</p>}
        {messages.map((m, i) => <article className={`assistant-dock-message ${m.role}`} key={`${i}-${m.role}`}><b>{m.role === "user" ? "You" : "AI"}</b><p>{m.content}</p></article>)}
        {busy && <p role="status" className="assistant-dock-note">Thinking…</p>}<div ref={end} />
      </div>
      {error && <p role="alert" className="assistant-dock-error">{error}</p>}
      <form onSubmit={(e) => void send(e)}><textarea aria-label="Your question" rows={2} maxLength={2000} value={draft} onChange={(e) => setDraft(e.target.value)} onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); e.currentTarget.form?.requestSubmit(); } }} placeholder={user && consent ? "Ask a question…" : "Enable access to chat"} disabled={!user || !consent || busy} /><button type="submit" disabled={!user || !consent || busy || !draft.trim()}>{busy ? "…" : "Send"}</button></form>
      <footer>{provider ? `Powered by ${provider}` : "Enter to send · Shift+Enter for a new line"}</footer>
    </section>}
    <button type="button" className="assistant-dock-launch" aria-expanded={open} aria-label={open ? "Close AI assistant" : "Open AI assistant"} onClick={() => setOpen((v) => !v)}><span aria-hidden="true">✦</span><span className="assistant-dock-launch-label">AI assistant</span></button>
  </>;
}
