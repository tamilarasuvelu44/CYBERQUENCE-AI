import { FormEvent, useState } from "react";
import { Link } from "react-router-dom";
import Layout from "../components/Layout";
import ResultCard from "../components/ResultCard";
import { api, upload } from "../api";
import { Analysis, Extraction } from "../types";

type Mode = "text" | "url" | "email" | "image" | "pdf" | "document" | "audio";
const TEXT_MODES = {
  text: { label: "Message / transcript", path: "/analyze/text", field: "text", hint: "Paste an SMS, WhatsApp message or call transcript you received.", rows: 6, max: 10000 },
  url: { label: "URL", path: "/analyze/url", field: "url", hint: "Paste a link. It is analysed offline and never opened.", rows: 2, max: 2048 },
  email: { label: "Email", path: "/analyze/email", field: "raw", hint: "Paste the full email including headers if you can (Gmail: ⋮ → Show original).", rows: 12, max: 200000 },
} as const;
const FILE_MODES = {
  image: { label: "Screenshot / image", accept: ".png,.jpg,.jpeg,.webp", hint: "PNG, JPEG or WebP, up to 8 MB. Text is read with OCR and QR codes are decoded (never opened)." },
  pdf: { label: "PDF", accept: ".pdf", hint: "Up to 10 MB, 30 pages. Password-protected PDFs are refused. The PDF is never opened or run." },
  document: { label: "DOCX / TXT", accept: ".docx,.txt", hint: "Word (.docx) or plain text, up to 10 MB. Macros and embedded content are never run. Password-protected files are refused." },
  audio: { label: "Audio", accept: ".wav,.mp3,.m4a,.ogg,.flac", hint: "A recording you made or received, up to 25 MB / 10 min. The first use downloads a small speech model." },
} as const;

export default function Scanner() {
  const [mode, setMode] = useState<Mode>("text");
  const [value, setValue] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [extraction, setExtraction] = useState<Extraction | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState<Analysis | null>(null);
  const isFile = mode in FILE_MODES;

  function reset(m: Mode) {
    setMode(m); setValue(""); setFile(null); setExtraction(null); setResult(null); setError("");
  }
  async function run<T>(fn: () => Promise<T>, then: (v: T) => void) {
    setError(""); setBusy(true);
    try { then(await fn()); } catch (err) { setError(err instanceof Error ? err.message : "Something went wrong"); } finally { setBusy(false); }
  }

  function submitText(e: FormEvent) {
    e.preventDefault();
    const t = TEXT_MODES[mode as keyof typeof TEXT_MODES];
    run(() => api<Analysis>(t.path, { method: "POST", body: JSON.stringify({ [t.field]: value }) }), setResult);
  }
  function extract(e: FormEvent) {
    e.preventDefault();
    if (!file) return;
    setResult(null);
    run(() => upload<Extraction>(`/extract/${mode}`, file), (x) => { setExtraction(x); setValue(x.text); });
  }
  function analyseExtracted() {
    if (!extraction) return;
    run(() => api<Analysis>("/analyze/multimodal", { method: "POST", body: JSON.stringify({
      source: extraction.source, text: value, flags: extraction.flags, qr_urls: extraction.qr_urls,
      ocr_confidence: extraction.ocr_confidence, language: extraction.language }) }), setResult);
  }

  return (
    <Layout>
      <h1 className="mb-1 text-2xl font-bold">Scanner</h1>
      <p className="mb-6 text-slate-400">Only what you submit here is analysed. Uploaded files are processed and discarded, never stored.</p>

      <div className="mb-4 flex flex-wrap gap-2" role="tablist">
        {([...Object.keys(TEXT_MODES), ...Object.keys(FILE_MODES)] as Mode[]).map((k) => (
          <button key={k} role="tab" aria-selected={mode === k} className={mode === k ? "btn-primary !py-1.5" : "btn-ghost !py-1.5"} onClick={() => reset(k)}>
            {k in TEXT_MODES ? TEXT_MODES[k as keyof typeof TEXT_MODES].label : FILE_MODES[k as keyof typeof FILE_MODES].label}
          </button>
        ))}
      </div>

      {!isFile && (() => { const t = TEXT_MODES[mode as keyof typeof TEXT_MODES]; return (
        <form onSubmit={submitText} className="card mb-6 space-y-3">
          <label htmlFor="content" className="text-sm text-slate-400">{t.hint}</label>
          <textarea id="content" className="input font-mono text-sm" rows={t.rows} value={value} required maxLength={t.max} onChange={(e) => setValue(e.target.value)} />
          <div className="flex items-center justify-between gap-3">
            <span className="text-xs text-slate-500">{value.length.toLocaleString()} / {t.max.toLocaleString()} characters</span>
            <div className="flex gap-2">
              <button type="button" className="btn-ghost !py-2" disabled={busy || !value} onClick={() => { setValue(""); setResult(null); setError(""); }}>Clear</button>
              <button className="btn-primary" disabled={busy || !value.trim()}>{busy ? "Analysing…" : "Analyse"}</button>
            </div>
          </div>
        </form>); })()}

      {isFile && (
        <form onSubmit={extract} className="card mb-6 space-y-3">
          <label htmlFor="file" className="text-sm text-slate-400">{FILE_MODES[mode as keyof typeof FILE_MODES].hint}</label>
          <input id="file" type="file" className="input" accept={FILE_MODES[mode as keyof typeof FILE_MODES].accept}
            onChange={(e) => { setFile(e.target.files?.[0] ?? null); setExtraction(null); setResult(null); }} />
          <button className="btn-primary" disabled={busy || !file}>{busy && !extraction ? "Reading file…" : "1. Extract text"}</button>
        </form>
      )}

      {error && <p role="alert" className="mb-4 rounded-lg bg-red-500/10 p-3 text-sm text-red-300">{error}</p>}

      {extraction && (
        <section className="card mb-6 space-y-3">
          <h2 className="font-semibold">2. Review what was extracted</h2>
          <p className="text-xs text-slate-500">
            Engine: {extraction.engine}
            {extraction.ocr_confidence !== null && ` · OCR confidence ${(extraction.ocr_confidence * 100).toFixed(0)}%`}
            {extraction.page_count !== null && ` · ${extraction.page_count} page(s)`}
            {extraction.language && ` · language: ${extraction.language}`}
          </p>
          {extraction.warnings.map((w) => <p key={w} className="rounded-lg bg-amber-500/10 p-2 text-sm text-amber-200">{w}</p>)}
          {extraction.flags.length > 0 && <p className="rounded-lg bg-red-500/10 p-2 text-sm text-red-300">File-level findings: {extraction.flags.join(", ")} (detected only; nothing was executed)</p>}
          {extraction.qr_urls.length > 0 && (
            <div className="rounded-lg bg-white/5 p-2 text-sm">QR code contents (not opened):
              <ul className="mt-1 list-disc pl-5 font-mono text-xs text-cyan-glow">{extraction.qr_urls.map((u) => <li key={u} className="break-all">{u}</li>)}</ul>
            </div>
          )}
          <label htmlFor="extracted" className="text-sm text-slate-400">Fix any mistakes before analysing. The text below is exactly what will be analysed.</label>
          <textarea id="extracted" className="input font-mono text-sm" rows={10} value={value} maxLength={20000} onChange={(e) => setValue(e.target.value)} />
          <button className="btn-primary" disabled={busy || (!value.trim() && extraction.qr_urls.length === 0)} onClick={analyseExtracted}>
            {busy ? "Analysing…" : "3. Analyse this text"}
          </button>
        </section>
      )}

      {result && (
        <>
          <p className="mb-3 text-sm">
            {result.saved ? <Link to={`/reports/${result.id}`} className="text-cyan-glow underline">Open the full evidence report (consequences, next steps, export)</Link>
              : <span className="text-amber-300">History saving is off, so this result was not stored. Turn it on in Privacy to get a full report and ThreatChain links.</span>}
          </p>
          <ResultCard r={result.result} />
        </>
      )}
    </Layout>
  );
}
