"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { Link } from "../routerCompat";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import Layout from "../components/Layout";
import { Button, ButtonLink, Card, PageHeader, StatusBadge } from "../components/ui";
import { useAuth } from "../auth";
import { api } from "../api";
import { HistoryItem, LABELS, ScanResult } from "../types";
import { DashboardData, fetchDashboardData } from "../dashboardApi";
import "./Dashboard.css";

interface HealthResponse {
  status: string;
}

interface AdminSystem {
  ml_model_loaded: boolean;
  model_version: string;
}

type CheckState = "success" | "warning" | "critical" | "neutral";

const distributionLabels: ScanResult["label"][] = [
  "high_risk",
  "suspicious",
  "low_risk",
  "unable_to_determine",
];
const validLabels = new Set<string>(distributionLabels);

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function isLabel(value: unknown): value is ScanResult["label"] {
  return typeof value === "string" && validLabels.has(value);
}

function isHistoryItem(value: unknown): value is HistoryItem {
  return isRecord(value)
    && typeof value.id === "string"
    && typeof value.kind === "string"
    && isLabel(value.label)
    && (value.risk_score === null || (typeof value.risk_score === "number" && Number.isFinite(value.risk_score)))
    && typeof value.input_preview === "string"
    && typeof value.created_at === "string"
    && !Number.isNaN(Date.parse(value.created_at));
}

function isHealthResponse(value: unknown): value is HealthResponse {
  return isRecord(value) && typeof value.status === "string";
}

function isAdminSystem(value: unknown): value is AdminSystem {
  return isRecord(value)
    && typeof value.ml_model_loaded === "boolean"
    && typeof value.model_version === "string";
}

function messageFor(error: unknown) {
  return error instanceof Error ? error.message : "The request failed unexpectedly.";
}

function dateLabel(value: string) {
  return new Date(`${value}T00:00:00`).toLocaleDateString(undefined, {
    month: "short",
    day: "numeric",
  });
}

function timestampLabel(value: string) {
  return new Date(value).toLocaleString(undefined, {
    month: "short",
    day: "numeric",
    hour: "numeric",
    minute: "2-digit",
  });
}

function labelVariant(label: ScanResult["label"]): "success" | "warning" | "critical" | "neutral" {
  if (label === "high_risk") return "critical";
  if (label === "suspicious") return "warning";
  if (label === "low_risk") return "success";
  return "neutral";
}

function MetricCard({ label, value, note }: { label: string; value: number | string | null | undefined; note: string }) {
  return (
    <Card className="dashboard-metric">
      <p className="dashboard-metric-label">{label}</p>
      <p className="dashboard-metric-value tabular-nums">
        {typeof value === "number" ? value.toLocaleString() : value ?? "—"}
      </p>
      <p className="dashboard-metric-note">{note}</p>
    </Card>
  );
}

function HealthRow({
  label,
  detail,
  state,
  status,
}: {
  label: string;
  detail: string;
  state: CheckState;
  status: string;
}) {
  return (
    <li className="dashboard-health-row">
      <div>
        <p className="dashboard-health-label">{label}</p>
        <p className="dashboard-health-detail">{detail}</p>
      </div>
      <StatusBadge variant={state}>{status}</StatusBadge>
    </li>
  );
}

function DashboardHistoryRow({ item }: { item: HistoryItem }) {
  return (
    <li>
      <Link to={`/reports/${item.id}`} className="dashboard-history-link">
        <StatusBadge variant={labelVariant(item.label)}>{LABELS[item.label].text}</StatusBadge>
        <span className="dashboard-history-kind">{item.kind}</span>
        <span className="dashboard-history-preview">{item.input_preview}</span>
        <time className="dashboard-history-time" dateTime={item.created_at}>
          {timestampLabel(item.created_at)}
        </time>
      </Link>
    </li>
  );
}

export default function Dashboard() {
  const { user } = useAuth();
  const isAdmin = user?.role === "admin";
  const [dashboard, setDashboard] = useState<DashboardData | null>(null);
  const [history, setHistory] = useState<HistoryItem[] | null>(null);
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [readiness, setReadiness] = useState<HealthResponse | null>(null);
  const [dashboardError, setDashboardError] = useState("");
  const [historyError, setHistoryError] = useState("");
  const [healthError, setHealthError] = useState("");
  const [readinessError, setReadinessError] = useState("");
  const [refreshing, setRefreshing] = useState(true);
  const [adminSystem, setAdminSystem] = useState<AdminSystem | null>(null);
  const [modelError, setModelError] = useState("");
  const [checkingModel, setCheckingModel] = useState(false);
  const requestId = useRef(0);

  const refresh = useCallback(async () => {
    const request = ++requestId.current;
    const isCurrent = () => request === requestId.current;
    setRefreshing(true);
    setDashboard(null);
    setHistory(null);
    setHealth(null);
    setReadiness(null);
    setDashboardError("");
    setHistoryError("");
    setHealthError("");
    setReadinessError("");

    await Promise.all([
      fetchDashboardData()
        .then((result) => {
          if (isCurrent()) setDashboard(result);
        })
        .catch((error: unknown) => {
          if (isCurrent()) setDashboardError(messageFor(error));
        }),
      api<unknown>("/history?limit=5&offset=0")
        .then((result) => {
          if (!Array.isArray(result) || !result.every(isHistoryItem)) {
            throw new Error("The history endpoint returned an invalid response.");
          }
          if (isCurrent()) setHistory(result);
        })
        .catch((error: unknown) => {
          if (isCurrent()) setHistoryError(messageFor(error));
        }),
      api<unknown>("/health")
        .then((result) => {
          if (!isHealthResponse(result)) throw new Error("The API health endpoint returned an invalid response.");
          if (isCurrent()) setHealth(result);
        })
        .catch((error: unknown) => {
          if (isCurrent()) setHealthError(messageFor(error));
        }),
      api<unknown>("/health/ready")
        .then((result) => {
          if (!isHealthResponse(result)) throw new Error("The readiness endpoint returned an invalid response.");
          if (isCurrent()) setReadiness(result);
        })
        .catch((error: unknown) => {
          if (isCurrent()) setReadinessError(messageFor(error));
        }),
    ]);

    if (isCurrent()) setRefreshing(false);
  }, []);

  useEffect(() => {
    void refresh();
    return () => {
      requestId.current += 1;
    };
  }, [refresh]);

  async function checkModelStatus() {
    setCheckingModel(true);
    setModelError("");
    try {
      const result = await api<unknown>("/admin/system");
      if (!isAdminSystem(result)) throw new Error("The system status endpoint returned an invalid response.");
      setAdminSystem(result);
    } catch (error) {
      setModelError(messageFor(error));
    } finally {
      setCheckingModel(false);
    }
  }

  const flagged = dashboard
    ? (dashboard.by_label.high_risk ?? 0) + (dashboard.by_label.suspicious ?? 0)
    : null;
  const hasRecentActivity = dashboard?.daily.some((entry) => entry.scans > 0) ?? false;

  return (
    <Layout dashboard>
      <PageHeader
        title="Security overview"
        description={`Welcome, ${user?.full_name}. Every count reflects your saved scan data.`}
        actions={
          <>
            <Button variant="secondary" onClick={() => void refresh()} disabled={refreshing}>
              {refreshing ? "Refreshing…" : "Refresh"}
            </Button>
            <ButtonLink to="/scan">Launch scanner</ButtonLink>
          </>
        }
      />

      {dashboard && !dashboard.history_saved && (
        <p className="dashboard-notice" role="status">
          History saving is off, so new scans are not counted here.           Change this in{" "}
          <Link to="/settings">Settings</Link>.
        </p>
      )}

      <section className="dashboard-metrics" aria-label="Saved scan summary" aria-busy={refreshing}>
        <MetricCard label="Saved scans" value={dashboard?.total_scans} note="Across saved history" />
        <MetricCard label="Flagged scans" value={flagged} note="High risk or suspicious" />
        <MetricCard label="Low-risk scans" value={dashboard?.by_label.low_risk} note="Not proof of safety" />
        <MetricCard label="Linked chains" value={dashboard?.chains} note="Across your saved scans" />
        <MetricCard label="Identifiers seen" value={dashboard?.entities} note="In saved scan evidence" />
        <MetricCard label="Detection accuracy" value="Unavailable" note="No per-user metric is exposed" />
      </section>
      {dashboardError && (
        <p className="dashboard-error" role="alert">
          {dashboard ? "Dashboard refresh failed; the last loaded metrics remain visible" : "Dashboard data could not be loaded"}: {dashboardError}
        </p>
      )}

      {dashboard && dashboard.likely_coordinated > 0 && (
        <p className="dashboard-notice dashboard-notice--critical" role="status">
          {dashboard.likely_coordinated} of your saved chains share contact details.{" "}
          <Link to="/chains">Review threat chains</Link>.
        </p>
      )}

      <div className="dashboard-panels dashboard-panels--primary">
        <Card className="dashboard-panel">
          <div className="dashboard-panel-heading">
            <div>
              <h2>Threat distribution</h2>
              <p>Classification of your saved scans</p>
            </div>
            {dashboard && <span className="dashboard-panel-total">{dashboard.total_scans.toLocaleString()} total</span>}
          </div>
          {dashboardError ? (
            <p className="dashboard-empty">Distribution is unavailable until dashboard data loads.</p>
          ) : !dashboard ? (
            <p className="dashboard-empty" role="status">Loading distribution…</p>
          ) : dashboard.total_scans === 0 ? (
            <p className="dashboard-empty">No saved scans to classify yet.</p>
          ) : (
            <ul className="dashboard-distribution">
              {distributionLabels.map((label) => {
                const count = dashboard.by_label[label] ?? 0;
                const percentage = (count / dashboard.total_scans) * 100;
                return (
                  <li key={label} className="dashboard-distribution-row">
                    <div className="dashboard-distribution-label">
                      <span>{LABELS[label].text}</span>
                      <span className="tabular-nums">{count.toLocaleString()}</span>
                    </div>
                    <div
                      className="dashboard-distribution-track"
                      role="img"
                      aria-label={`${LABELS[label].text}: ${count.toLocaleString()} of ${dashboard.total_scans.toLocaleString()} scans`}
                    >
                      <span className={`dashboard-distribution-fill dashboard-distribution-fill--${label}`} style={{ width: `${percentage}%` }} />
                    </div>
                  </li>
                );
              })}
            </ul>
          )}
        </Card>

        <Card className="dashboard-panel">
          <div className="dashboard-panel-heading">
            <div>
              <h2>Scan activity</h2>
              <p>Daily saved scans over the last 14 days</p>
            </div>
          </div>
          {dashboardError ? (
            <p className="dashboard-empty">Activity is unavailable until dashboard data loads.</p>
          ) : !dashboard ? (
            <p className="dashboard-empty" role="status">Loading activity…</p>
          ) : !hasRecentActivity ? (
            <p className="dashboard-empty">No saved scans in the last 14 days.</p>
          ) : (
            <>
              <div className="dashboard-chart" role="img" aria-label="Daily scan activity over the last 14 days">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={dashboard.daily} margin={{ top: 8, right: 4, bottom: 0, left: -18 }}>
                    <CartesianGrid stroke="rgba(148, 163, 184, 0.13)" vertical={false} />
                    <XAxis dataKey="date" tickFormatter={dateLabel} stroke="#A4B2C4" fontSize={11} tickLine={false} axisLine={false} />
                    <YAxis allowDecimals={false} stroke="#A4B2C4" fontSize={11} tickLine={false} axisLine={false} />
                    <Tooltip
                      contentStyle={{ background: "#0C1423", border: "1px solid rgba(148, 163, 184, 0.24)", borderRadius: 10 }}
                      labelFormatter={(value) => dateLabel(String(value))}
                      formatter={(value) => [value, "Saved scans"]}
                    />
                    <Bar dataKey="scans" fill="#00E5FF" radius={[4, 4, 0, 0]} maxBarSize={28} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
              <table className="dashboard-sr-only">
                <caption>Daily saved scans during the last 14 days</caption>
                <thead><tr><th scope="col">Date</th><th scope="col">Scans</th></tr></thead>
                <tbody>
                  {dashboard.daily.map((entry) => (
                    <tr key={entry.date}><th scope="row">{dateLabel(entry.date)}</th><td>{entry.scans}</td></tr>
                  ))}
                </tbody>
              </table>
            </>
          )}
        </Card>
      </div>

      <div className="dashboard-panels dashboard-panels--secondary">
        <Card className="dashboard-panel">
          <div className="dashboard-panel-heading">
            <div>
              <h2>Recent scan history</h2>
              <p>Latest saved scans across all analysis types</p>
            </div>
            <ButtonLink to="/history" variant="secondary" size="sm">View history</ButtonLink>
          </div>
          {historyError ? (
            <p className="dashboard-error" role="alert">Recent history could not be loaded: {historyError}</p>
          ) : history === null ? (
            <p className="dashboard-empty" role="status">Loading recent scans…</p>
          ) : history.length === 0 ? (
            <div className="dashboard-empty-state">
              <p>No saved scans yet.</p>
              <ButtonLink to="/scan" variant="secondary" size="sm">Run your first scan</ButtonLink>
            </div>
          ) : (
            <ul className="dashboard-history-list">
              {history.map((item) => <DashboardHistoryRow key={item.id} item={item} />)}
            </ul>
          )}
        </Card>

        <Card className="dashboard-panel">
          <div className="dashboard-panel-heading">
            <div>
              <h2>System health</h2>
              <p>Status from the existing service checks</p>
            </div>
          </div>
          <ul className="dashboard-health-list">
            <HealthRow
              label="API"
              detail="Public health check"
              state={healthError ? "critical" : !health ? "neutral" : health.status === "ok" ? "success" : "warning"}
              status={healthError ? "Unavailable" : health?.status === "ok" ? "Operational" : health?.status ?? "Checking"}
            />
            <HealthRow
              label="Database"
              detail="Readiness check"
              state={readinessError ? "critical" : !readiness ? "neutral" : readiness.status === "ready" ? "success" : "warning"}
              status={readinessError ? "Unavailable" : readiness?.status === "ready" ? "Ready" : readiness?.status ?? "Checking"}
            />
          </ul>
          {(healthError || readinessError) && (
            <p className="dashboard-health-error" role="alert">
              {healthError && <>API check failed: {healthError}</>}
              {healthError && readinessError && <br />}
              {readinessError && <>Database check failed: {readinessError}</>}
            </p>
          )}

          <div className="dashboard-model-status">
            <div className="dashboard-model-heading">
              <div>
                <p className="dashboard-health-label">AI model</p>
                <p className="dashboard-health-detail">
                  {isAdmin ? "Admin system status; checking may load the model." : "Model state is restricted to administrators."}
                </p>
              </div>
              <StatusBadge variant={adminSystem ? (adminSystem.ml_model_loaded ? "success" : "neutral") : "neutral"}>
                {adminSystem ? (adminSystem.ml_model_loaded ? "Loaded" : "Not loaded") : "Not checked"}
              </StatusBadge>
            </div>
            {adminSystem && <p className="dashboard-model-version">Version: {adminSystem.model_version || "Not reported"}</p>}
            {modelError && <p className="dashboard-health-error" role="alert">Model status could not be loaded: {modelError}</p>}
            {isAdmin && (
              <div className="dashboard-model-actions">
                <Button variant="subtle" size="sm" onClick={() => void checkModelStatus()} disabled={checkingModel}>
                  {checkingModel ? "Checking…" : adminSystem ? "Refresh model status" : "Check model status"}
                </Button>
                <Link to="/admin">Admin console</Link>
              </div>
            )}
          </div>
        </Card>
      </div>
    </Layout>
  );
}
