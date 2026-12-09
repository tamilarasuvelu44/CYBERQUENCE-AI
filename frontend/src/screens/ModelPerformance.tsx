"use client";

import { useState } from "react";
import { useAuth } from "../auth";
import { api } from "../api";
import Layout from "../components/Layout";
import { Button, Card, PageHeader, StatusBadge } from "../components/ui";
import "./Insights.css";

interface ArtifactStatus {
  loaded: boolean;
  metadata_present: boolean;
}

interface UrlBertStatus {
  model: string;
  available: boolean;
  loaded: boolean;
  device: string;
}

interface ModelStatus {
  message: ArtifactStatus;
  url: ArtifactStatus;
  urlbert: UrlBertStatus;
  screenshot: ArtifactStatus;
  model_version: string;
}

interface EvaluationRow {
  method: string;
  precision: number;
  recall: number;
  f1: number;
  false_positive_rate: number;
  false_negative_rate: number;
  auc: number;
  brier: number;
  abstain_rate: number;
}

interface Evaluation {
  rules_only: EvaluationRow;
  ml_only: EvaluationRow;
  hybrid: EvaluationRow;
  data: string;
  split: string;
  n: number;
  latency_ms_mean_hybrid?: number;
}

interface AdminSystem {
  evaluation: Evaluation | null;
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function isArtifactStatus(value: unknown): value is ArtifactStatus {
  return isRecord(value)
    && typeof value.loaded === "boolean"
    && typeof value.metadata_present === "boolean";
}

function isModelStatus(value: unknown): value is ModelStatus {
  return isRecord(value)
    && isArtifactStatus(value.message)
    && isArtifactStatus(value.url)
    && isArtifactStatus(value.screenshot)
    && isRecord(value.urlbert)
    && typeof value.urlbert.model === "string"
    && typeof value.urlbert.available === "boolean"
    && typeof value.urlbert.loaded === "boolean"
    && typeof value.urlbert.device === "string"
    && typeof value.model_version === "string";
}

function isEvaluationRow(value: unknown): value is EvaluationRow {
  return isRecord(value)
    && typeof value.method === "string"
    && ["precision", "recall", "f1", "false_positive_rate", "false_negative_rate", "auc", "brier", "abstain_rate"]
      .every((field) => typeof value[field] === "number" && Number.isFinite(value[field]));
}

function isEvaluation(value: unknown): value is Evaluation {
  return isRecord(value)
    && isEvaluationRow(value.rules_only)
    && isEvaluationRow(value.ml_only)
    && isEvaluationRow(value.hybrid)
    && typeof value.data === "string"
    && typeof value.split === "string"
    && typeof value.n === "number"
    && Number.isInteger(value.n)
    && value.n >= 0
    && (value.latency_ms_mean_hybrid === undefined
      || (typeof value.latency_ms_mean_hybrid === "number" && Number.isFinite(value.latency_ms_mean_hybrid)));
}

function isAdminSystem(value: unknown): value is AdminSystem {
  return isRecord(value) && (value.evaluation === null || isEvaluation(value.evaluation));
}

function messageFor(error: unknown) {
  return error instanceof Error ? error.message : "The request failed unexpectedly.";
}

function artifactState(status: ArtifactStatus) {
  if (status.loaded) return { text: "Loaded", variant: "success" as const };
  return status.metadata_present
    ? { text: "Not loaded", variant: "warning" as const }
    : { text: "Unavailable", variant: "neutral" as const };
}

function ModelCard({
  title,
  description,
  status,
}: {
  title: string;
  description: string;
  status: ArtifactStatus;
}) {
  const state = artifactState(status);
  return (
    <Card className="model-card">
      <div className="model-card-heading">
        <div>
          <h3>{title}</h3>
          <p>{description}</p>
        </div>
        <StatusBadge variant={state.variant}>{state.text}</StatusBadge>
      </div>
      <p className="model-card-meta">
        Training metadata file: {status.metadata_present ? "present" : "not present"}
      </p>
    </Card>
  );
}

export default function ModelPerformance() {
  const { user } = useAuth();
  const isAdmin = user?.role === "admin";
  const [status, setStatus] = useState<ModelStatus | null>(null);
  const [evaluation, setEvaluation] = useState<Evaluation | null>(null);
  const [checking, setChecking] = useState(false);
  const [statusError, setStatusError] = useState("");
  const [evaluationError, setEvaluationError] = useState("");

  async function inspectModels() {
    setChecking(true);
    setStatus(null);
    setEvaluation(null);
    setStatusError("");
    setEvaluationError("");

    try {
      const result = await api<unknown>("/ml/status");
      if (!isModelStatus(result)) throw new Error("The model-status endpoint returned an invalid response.");
      setStatus(result);
    } catch (error) {
      setStatusError(messageFor(error));
    }

    if (isAdmin) {
      try {
        const result = await api<unknown>("/admin/system");
        if (!isAdminSystem(result)) throw new Error("The admin system endpoint returned an invalid response.");
        setEvaluation(result.evaluation);
      } catch (error) {
        setEvaluationError(messageFor(error));
      }
    }

    setChecking(false);
  }

  const rows = evaluation
    ? [evaluation.rules_only, evaluation.ml_only, evaluation.hybrid]
    : [];

  return (
    <Layout dashboard>
      <PageHeader
        title="Model performance"
        description="Model status is inspected on request. The status check may load available models into memory; evaluation metrics are shown only when the backend report provides them."
        actions={
          <Button onClick={() => void inspectModels()} disabled={checking}>
            {checking ? "Checking models..." : status ? "Refresh model status" : "Inspect model status"}
          </Button>
        }
      />

      {statusError && <p className="dashboard-error" role="alert">Model status could not be loaded: {statusError}</p>}
      {status && (
        <>
          <p className="model-version">Backend-reported model version: <code>{status.model_version || "Not reported"}</code></p>
          <section className="model-grid" aria-label="Model availability">
            <ModelCard
              title="Message model"
              description="Text analysis classifier"
              status={status.message}
            />
            <ModelCard
              title="URL model"
              description="Character TF-IDF classifier"
              status={status.url}
            />
            <Card className="model-card">
              <div className="model-card-heading">
                <div>
                  <h3>{status.urlbert.model}</h3>
                  <p>Additional URL analysis model</p>
                </div>
                <StatusBadge variant={status.urlbert.loaded ? "success" : status.urlbert.available ? "warning" : "neutral"}>
                  {status.urlbert.loaded ? "Loaded" : status.urlbert.available ? "Available, not loaded" : "Unavailable"}
                </StatusBadge>
              </div>
              <p className="model-card-meta">Device: {status.urlbert.device}</p>
              <p className="model-card-meta">Training metadata: not reported by the status endpoint</p>
            </Card>
            <ModelCard
              title="Screenshot model"
              description="OCR text classifier used during screenshot analysis"
              status={status.screenshot}
            />
          </section>
          <p className="model-caveat">
            Loaded state reflects the result of this inspection. The endpoint does not expose per-model evaluation metrics or training details beyond metadata-file presence.
          </p>
        </>
      )}

      {!status && !checking && !statusError && (
        <Card className="model-empty">
          <h2>Model status has not been inspected</h2>
          <p>Choose "Inspect model status" to query the existing backend. The check can load installed model artifacts.</p>
        </Card>
      )}

      <Card className="model-evaluation">
        <div className="insight-panel-heading">
          <div>
            <h2>Evaluation report</h2>
            <p>Only aggregate evaluation data returned by the existing admin endpoint is eligible to appear here.</p>
          </div>
        </div>
        {evaluationError && <p className="dashboard-error" role="alert">Evaluation data could not be loaded: {evaluationError}</p>}
        {!isAdmin ? (
          <p className="dashboard-empty">Quantitative evaluation data is restricted to administrators by the existing API.</p>
        ) : !status && !evaluationError ? (
          <p className="dashboard-empty">Inspect model status to check for an available backend evaluation report.</p>
        ) : evaluationError ? null : evaluation === null ? (
          <p className="dashboard-empty">No evaluation report is available. Precision, recall, F1-score, and confusion-matrix data are not provided.</p>
        ) : (
          <>
            <p className="model-evaluation-source">{evaluation.data} Split: {evaluation.split}; n={evaluation.n.toLocaleString()}.</p>
            <div className="history-table-wrap">
              <table className="history-table model-evaluation-table">
                <caption>Evaluation metrics returned by the backend report</caption>
                <thead>
                  <tr>
                    <th scope="col">Method</th>
                    <th scope="col">Precision</th>
                    <th scope="col">Recall</th>
                    <th scope="col">F1</th>
                    <th scope="col">False-positive rate</th>
                    <th scope="col">False-negative rate</th>
                    <th scope="col">AUC</th>
                    <th scope="col">Brier</th>
                    <th scope="col">Abstain</th>
                  </tr>
                </thead>
                <tbody>
                  {rows.map((row) => (
                    <tr key={row.method}>
                      <th scope="row">{row.method}</th>
                      {[row.precision, row.recall, row.f1, row.false_positive_rate, row.false_negative_rate, row.auc, row.brier, row.abstain_rate]
                        .map((value, index) => <td key={index} className="tabular-nums">{value.toFixed(3)}</td>)}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            {evaluation.latency_ms_mean_hybrid !== undefined && (
              <p className="model-card-meta">Mean hybrid latency in report: {evaluation.latency_ms_mean_hybrid.toLocaleString()} ms.</p>
            )}
            <p className="model-caveat">
              The report's own data description and split are shown above. These aggregate text-pipeline results are not per-modality accuracy or a production guarantee; no confusion matrix is included.
            </p>
          </>
        )}
      </Card>
    </Layout>
  );
}
