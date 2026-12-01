import { Consequence, Safety } from "../types";

const SEV: Record<string, string> = { none: "text-slate-400", low: "text-emerald-300", moderate: "text-amber-300", high: "text-orange-400", severe: "text-red-400" };

export function ConsequenceBlock({ c }: { c: Consequence }) {
  return (
    <section className="card space-y-3">
      <h2 className="text-lg font-semibold">Possible consequences</h2>
      <p className="text-sm text-slate-300">Overall severity <b className={SEV[c.overall.severity]}>{c.overall.severity}</b> · likelihood <b>{c.overall.likelihood.replace(/_/g, " ")}</b>.
        <span className="text-slate-500"> Severity (how bad) and likelihood (how probable) are separate.</span></p>
      {c.dimensions.length === 0 && <p className="text-sm text-slate-400">No harm path was identified from the evidence.</p>}
      {c.dimensions.map((d) => (
        <div key={d.id} className="rounded-lg border border-white/10 p-3 text-sm">
          <div className="flex flex-wrap justify-between gap-2"><b>{d.label}</b>
            <span>severity <b className={SEV[d.severity]}>{d.severity}</b> · likelihood <b>{d.likelihood}</b></span></div>
          <p className="mt-1 text-slate-300">{d.what_could_happen}</p>
          <ul className="mt-2 list-disc pl-5 text-xs text-slate-400">{d.supporting.map((s, i) => <li key={i}>{s.description}: <code className="text-cyan-glow">{s.evidence}</code></li>)}</ul>
          <ul className="mt-2 list-disc pl-5 text-xs text-amber-200/80">{d.uncertainty.map((u) => <li key={u}>{u}</li>)}</ul>
        </div>
      ))}
      <p className="text-xs text-slate-500">{c.disclaimer}</p>
    </section>
  );
}

export function SafetyBlock({ s }: { s: Safety }) {
  const urg: Record<string, string> = { now: "bg-red-500/15 text-red-300", soon: "bg-amber-500/15 text-amber-300", optional: "bg-slate-500/15 text-slate-300" };
  return (
    <section className="card space-y-4">
      <h2 className="text-lg font-semibold">Recommended next steps</h2>
      <ol className="space-y-2">
        {s.actions.map((a) => (
          <li key={a.id} className="rounded-lg border border-white/10 p-3 text-sm">
            <span className={`mr-2 rounded-full px-2 py-0.5 text-xs ${urg[a.urgency]}`}>{a.urgency}</span>{a.text}
            <span className="mt-1 block text-xs text-slate-500">Why: {a.why}</span>
          </li>
        ))}
      </ol>
      {s.if_already_acted.length > 0 && (
        <div><h3 className="mb-2 font-semibold">If you have already acted</h3>
          <ul className="space-y-1 text-sm text-slate-300">{s.if_already_acted.map((x) => <li key={x.if}><b>{x.if}:</b> {x.do}</li>)}</ul></div>
      )}
      {s.reporting.length > 0 && (
        <div><h3 className="mb-2 font-semibold">Where to report (India)</h3>
          <ul className="space-y-1 text-sm text-slate-300">{s.reporting.map((r) => <li key={r.name}><b>{r.name}</b>: {r.when}. {r.how}</li>)}</ul>
          <p className="mt-1 text-xs text-slate-500">Confirm details on the official sites before relying on them.</p></div>
      )}
      <p className="text-xs text-slate-500">{s.never_automatic}</p>
    </section>
  );
}
