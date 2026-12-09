"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { Link } from "../routerCompat";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api } from "../api";
import { fetchDashboardData, DashboardData } from "../dashboardApi";
import { Button, ButtonLink, Card, PageHeader, StatusBadge } from "../components/ui";
import Layout from "../components/Layout";
import { LABELS, ScanResult } from "../types";
import "./Insights.css";

interface ChainSummary {
  id: string;
  status: string;
  size: number;
  span_days: number;
  channels: string[];
}

const labelOrder: ScanResult["label"][] = [
  "high_risk",
  "suspicious",
  "low_risk",
  "unable_to_determine",
];

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function isChainSummary(value: unknown): value is ChainSummary {
  return isRecord(value)
    && typeof value.id === "string"
    && typeof value.status === "string"
    && typeof value.size === "number"
    && Number.isInteger(value.size)
    && value.size > 0
    && typeof value.span_days === "number"
    && Number.isFinite(value.span_days)
    && value.span_days >= 0
    && Array.isArray(value.channels)
    && value.channels.every((channel) => typeof channel === "string");
}

function dateLabel(value: string) {
  return new Date(`${value}T00:00:00`).toLocaleDateString(undefined, {
    month: "short",
    day: "numeric",
  });
}

function messageFor(error: unknown) {
  return error instanceof Error ? error.message : "The request failed unexpectedly.";
}

function chainVariant(status: string): "warning" | "neutral" {
  return status === "likely_coordinated" ? "warning" : "neutral";
}

export default function ThreatIntelligence() {
  const [dashboard, setDashboard] = useState<DashboardData | null>(null);
  const [chains, setChains] = useState<ChainSummary[] | null>(null);
  const [dashboardError, setDashboardError] = useState("");
  const [chainsError, setChainsError] = useState("");
  const [refreshing, setRefreshing] = useState(true);
  const requestId = useRef(0);

  const refresh = useCallback(async () => {
    const request = ++requestId.current;
    const isCurrent = () => request === requestId.current;
    setRefreshing(true);
    setDashboard(null);
    setChains(null);
    setDashboardError("");
    setChainsError("");

    await Promise.all([
      fetchDashboardData()
        .then((result) => {
          if (isCurrent()) setDashboard(result);
        })
        .catch((error: unknown) => {
          if (isCurrent()) setDashboardError(messageFor(error));
        }),
      api<unknown>("/threatchain")
        .then((result) => {
          if (!Array.isArray(result) || !result.every(isChainSummary)) {
            throw new Error("The threat-chain endpoint returned an invalid response.");
          }
          if (isCurrent()) setChains(result);
        })
        .catch((error: unknown) => {
          if (isCurrent()) setChainsError(messageFor(error));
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

  const flagged = dashboard
    ? (dashboard.by_label.high_risk ?? 0) + (dashboard.by_label.suspicious ?? 0)
    : null;
  const hasActivity = dashboard?.daily.some((entry) => entry.scans > 0) ?? false;

  return (
    <Layout dashboard>
      <PageHeader
        title="Threat intelligence"
        description="Signals from your saved scans and linked-scan analysis. These views do not identify or attribute external campaigns."
        actions={
          <Button variant="secondary" onClick={() => void refresh()} disabled={refreshing}>
            {refreshing ? "Refreshing..." : "Refresh"}
          </Button>
        }
      />

      {dashboard && !dashboard.history_saved && (
        <p className="dashboard-notice" role="status">
          History saving is off, so new scans will not appear in these statistics.{" "}
          <Link to="/settings">Review your settings</Link>.
        </p>
      )}
      {dashboardError && (
        <p className="dashboard-error" role="alert">
          Threat statistics could not be loaded: {dashboardError}
        </p>
      )}
      {chainsError && (
        <p className="dashboard-error" role="alert">
          Linked scan groups could not be loaded: {chainsError}
        </p>
      )}

      <section className="insight-metrics" aria-label="Saved scan statistics" aria-busy={refreshing}>
        <Card className="insight-metric">
          <p className="insight-metric-label">Saved scans</p>
          <p className="insight-metric-value tabular-nums">{dashboard?.total_scans.toLocaleString() ?? "Unavailable"}</p>
          <p className="insight-metric-note">Your saved history</p>
        </Card>
        <Card className="insight-metric">
          <p className="insight-metric-label">Flagged results</p>
          <p className="insight-metric-value tabular-nums">{flagged?.toLocaleString() ?? "Unavailable"}</p>
          <p className="insight-metric-note">High risk or suspicious</p>
        </Card>
        <Card className="insight-metric">
          <p className="insight-metric-label">Unable to determine</p>
          <p className="insight-metric-value tabular-nums">{dashboard?.by_label.unable_to_determine?.toLocaleString() ?? "Unavailable"}</p>
          <p className="insight-metric-note">Results without a verdict</p>
        </Card>
        <Card className="insight-metric">
          <p className="insight-metric-label">Likely coordinated groups</p>
          <p className="insight-metric-value tabular-nums">{dashboard?.likely_coordinated.toLocaleString() ?? "Unavailable"}</p>
          <p className="insight-metric-note">Linked-scan signal, not attribution</p>
        </Card>
      </section>

      <div className="insight-panels">
        <Card className="insight-panel">
          <div className="insight-panel-heading">
            <div>
              <h2>Classification distribution</h2>
              <p>Labels assigned to your saved scans</p>
            </div>
            {dashboard && <span className="dashboard-panel-total">{dashboard.total_scans.toLocaleString()} total</span>}
          </div>
          {dashboardError ? (
            <p className="dashboard-empty">Classification data is unavailable.</p>
          ) : !dashboard ? (
            <p className="dashboard-empty" role="status">Loading classifications...</p>
          ) : dashboard.total_scans === 0 ? (
            <p className="dashboard-empty">No saved scans to classify yet.</p>
          ) : (
            <ul className="dashboard-distribution">
              {labelOrder.map((label) => {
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
                      aria-label={`${LABELS[label].text}: ${count.toLocaleString()} of ${dashboard.total_scans.toLocaleString()} saved scans`}
                    >
                      <span className={`dashboard-distribution-fill dashboard-distribution-fill--${label}`} style={{ width: `${percentage}%` }} />
                    </div>
                  </li>
                );
              })}
            </ul>
          )}
        </Card>

        <Card className="insight-panel">
          <div className="insight-panel-heading">
            <div>
              <h2>Saved scan activity</h2>
              <p>Daily totals over the last 14 days</p>
            </div>
          </div>
          {dashboardError ? (
            <p className="dashboard-empty">Activity data is unavailable.</p>
          ) : !dashboard ? (
            <p className="dashboard-empty" role="status">Loading activity...</p>
          ) : !hasActivity ? (
            <p className="dashboard-empty">No saved scans in the last 14 days.</p>
          ) : (
            <>
              <div className="insight-chart" role="img" aria-label="Daily saved scan activity for the last 14 days">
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
              <table className="sr-only">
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

      <Card className="insight-panel insight-chains">
        <div className="insight-panel-heading">
          <div>
            <h2>Linked scan groups</h2>
            <p>Relationships derived from your saved scan evidence</p>
          </div>
          <ButtonLink to="/chains" variant="secondary" size="sm">Open threat chains</ButtonLink>
        </div>
        <p className="insight-caveat">
          A linked group is a signal for review, not proof of a coordinated campaign or threat actor. Campaign-specific trend data is not provided by the existing API.
        </p>
        {chainsError ? (
          <p className="dashboard-empty">Linked groups are unavailable.</p>
        ) : chains === null ? (
          <p className="dashboard-empty" role="status">Loading linked groups...</p>
        ) : chains.length === 0 ? (
          <p className="dashboard-empty">No linked scan groups were found in your saved history.</p>
        ) : (
          <ul className="insight-chain-list">
            {chains.slice(0, 6).map((chain) => (
              <li key={chain.id}>
                <Link to={`/chains/${chain.id}`} className="insight-chain-link">
                  <span>{chain.size} linked scans</span>
                  <StatusBadge variant={chainVariant(chain.status)}>{chain.status.replace(/_/g, " ")}</StatusBadge>
                  <span>{chain.span_days} day{chain.span_days === 1 ? "" : "s"}</span>
                  <span>{chain.channels.length ? chain.channels.join(", ") : "No channel reported"}</span>
                </Link>
              </li>
            ))}
          </ul>
        )}
      </Card>
    </Layout>
  );
}
