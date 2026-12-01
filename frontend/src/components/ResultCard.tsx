import { LABELS, ScanResult } from "../types";

export default function ResultCard({ r }: { r: ScanResult }) {
  const l = LABELS[r.label];
  const pct = r.risk_score === null ? 0 : Math.round(r.risk_score * 100);
  return (
    <section className="card space-y-5" aria-live="polite">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <span className={`rounded-full border px-4 py-1.5 text-sm font-semibold ${l.cls}`}>{l.text}</span>
        <span className="text-sm text-slate-400">
          Confidence: <b className="text-slate-200">{r.confidence}</b> <span className="text-xs">(qualitative, not calibrated)</span>
        </span>
      </div>

      <p className="text-slate-200">{r.summary}</p>

      {r.risk_score !== null && (
        <div>
          <div className="mb-1 flex justify-between text-xs text-slate-400">
            <span>Risk score</span><span>{pct}%</span>
          </div>
          <div className="h-2 overflow-hidden rounded-full bg-white/10" role="progressbar" aria-valuenow={pct} aria-valuemin={0} aria-valuemax={100}>
            <div className="h-full rounded-full bg-gradient-to-r from-cyan-glow to-violet-glow" style={{ width: `${pct}%` }} />
          </div>
          <p className="mt-1 text-xs text-slate-500">
            Rules: {r.scores.rules?.toFixed(2) ?? "–"} · ML: {r.scores.ml === null ? "not used" : r.scores.ml.toFixed(2)}
          </p>
        </div>
      )}

      {r.notes.map((n) => <p key={n} className="rounded-lg bg-amber-500/10 p-3 text-sm text-amber-200">{n}</p>)}

      {r.indicators.length > 0 && (
        <div>
          <h3 className="mb-2 font-semibold">Observed evidence</h3>
          <ul className="space-y-2">
            {r.indicators.map((i, idx) => (
              <li key={i.id + idx} className="rounded-lg border border-white/10 p-3 text-sm">
                <div className="flex items-center justify-between gap-2">
                  <span>{i.description}</span>
                  <span className="shrink-0 text-xs text-slate-500">{i.strong ? "strong · " : ""}{i.category}</span>
                </div>
                <code className="mt-1 block break-all text-xs text-cyan-glow">{i.evidence}</code>
              </li>
            ))}
          </ul>
        </div>
      )}

      {r.inferences.length > 0 && (
        <div>
          <h3 className="mb-2 font-semibold">Inferences <span className="text-xs font-normal text-slate-500">(interpretation, not verified fact)</span></h3>
          <ul className="list-disc space-y-1 pl-5 text-sm text-slate-300">{r.inferences.map((t) => <li key={t}>{t}</li>)}</ul>
        </div>
      )}

      <div>
        <h3 className="mb-2 font-semibold">What is missing</h3>
        <ul className="list-disc space-y-1 pl-5 text-sm text-slate-400">{r.missing_evidence.map((t) => <li key={t}>{t}</li>)}</ul>
      </div>
      <p className="text-xs text-slate-500">{r.limitations.join(" ")} Engine: {r.model_version}.</p>
    </section>
  );
}
