import { LABELS, ScanResult } from "../types";
import { StatusBadge } from "./ui";

export default function ResultCard({ r }: { r: ScanResult }) {
  const label = LABELS[r.label];
  const variant = r.label === "high_risk" ? "critical"
    : r.label === "suspicious" ? "warning"
      : r.label === "low_risk" ? "success" : "neutral";
  const pct = r.risk_score === null ? 0 : Math.round(r.risk_score * 100);
  return (
    <section className="card scanner-result-card" aria-live="polite">
      <div className="scanner-result-topline">
        <StatusBadge variant={variant}>{label.text}</StatusBadge>
        <p className="scanner-result-confidence">
          Confidence: <strong>{r.confidence}</strong> <span>(qualitative, not calibrated)</span>
        </p>
      </div>

      <p className="scanner-result-summary">{r.summary}</p>

      {r.risk_score !== null && (
        <div className="scanner-risk-score">
          <div className="scanner-risk-label">
            <span>Risk score</span><span className="tabular-nums">{pct}%</span>
          </div>
          <div className="scanner-risk-track" role="progressbar" aria-label="Risk score" aria-valuenow={pct} aria-valuemin={0} aria-valuemax={100} aria-valuetext={`${pct} percent risk score`}>
            <div className="scanner-risk-fill" style={{ width: `${pct}%` }} />
          </div>
          <p className="scanner-risk-help">A triage signal, not a probability.</p>
        </div>
      )}

      <p className="scanner-model-scores">
        {r.scores.rules === null && r.scores.ml === null
          ? "No component scores were returned for this result."
          : `Rules: ${r.scores.rules?.toFixed(2) ?? "not reported"} / ML: ${r.scores.ml === null ? "not used" : r.scores.ml.toFixed(2)}`}
      </p>

      {r.notes.map((note) => <p key={note} className="scanner-result-note">{note}</p>)}

      {r.indicators.length > 0 && (
        <div className="scanner-result-section">
          <h3>Observed evidence</h3>
          <ul className="scanner-evidence-list">
            {r.indicators.map((indicator, idx) => (
              <li key={indicator.id + idx} className="scanner-evidence-item">
                <div className="scanner-evidence-heading">
                  <span>{indicator.description}</span>
                  <span className="scanner-evidence-category">{indicator.strong ? "Strong - " : ""}{indicator.category}</span>
                </div>
                <code>{indicator.evidence}</code>
              </li>
            ))}
          </ul>
        </div>
      )}

      {r.inferences.length > 0 && (
        <div className="scanner-result-section">
          <h3>Inferences <span>(interpretation, not verified fact)</span></h3>
          <ul className="scanner-result-list">{r.inferences.map((inference) => <li key={inference}>{inference}</li>)}</ul>
        </div>
      )}

      <div className="scanner-result-section">
        <h3>What is missing</h3>
        {r.missing_evidence.length > 0
          ? <ul className="scanner-result-list">{r.missing_evidence.map((item) => <li key={item}>{item}</li>)}</ul>
          : <p className="scanner-result-muted">No additional missing evidence was reported.</p>}
      </div>
      <p className="scanner-result-limitations">{r.limitations.join(" ")} Engine: {r.model_version}.</p>
    </section>
  );
}
