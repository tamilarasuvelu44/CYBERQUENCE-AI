"use client";

import { FormEvent, useCallback, useEffect, useRef, useState } from "react";
import { Link } from "../routerCompat";
import Layout from "../components/Layout";
import { api } from "../api";
import { Button, ButtonLink, Card, PageHeader, StatusBadge } from "../components/ui";
import { HistoryItem, LABELS } from "../types";
import "./Insights.css";

const PAGE_SIZE = 20;
const allowedLabels = new Set(["high_risk", "suspicious", "low_risk", "unable_to_determine"]);
const emptyFilters = { q: "", label: "", kind: "", since: "", until: "" };

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function isHistoryItem(value: unknown): value is HistoryItem {
  return isRecord(value)
    && typeof value.id === "string"
    && typeof value.kind === "string"
    && typeof value.label === "string"
    && allowedLabels.has(value.label)
    && (value.risk_score === null
      || (typeof value.risk_score === "number" && Number.isFinite(value.risk_score) && value.risk_score >= 0 && value.risk_score <= 1))
    && typeof value.input_preview === "string"
    && typeof value.created_at === "string"
    && !Number.isNaN(Date.parse(value.created_at));
}

function dateBoundary(value: string, endOfDay: boolean) {
  const date = new Date(`${value}T${endOfDay ? "23:59:59.999" : "00:00:00"}`);
  return date.toISOString();
}

function dateLabel(value: string) {
  return new Date(value).toLocaleString(undefined, {
    year: "numeric",
    month: "short",
    day: "numeric",
    hour: "numeric",
    minute: "2-digit",
  });
}

function messageFor(error: unknown) {
  return error instanceof Error ? error.message : "The request failed unexpectedly.";
}

function labelVariant(label: HistoryItem["label"]): "success" | "warning" | "critical" | "neutral" {
  if (label === "high_risk") return "critical";
  if (label === "suspicious") return "warning";
  if (label === "low_risk") return "success";
  return "neutral";
}

export default function History() {
  const [items, setItems] = useState<HistoryItem[] | null>(null);
  const [draft, setDraft] = useState(emptyFilters);
  const [filters, setFilters] = useState(emptyFilters);
  const [offset, setOffset] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [filterError, setFilterError] = useState("");
  const [deletingId, setDeletingId] = useState("");
  const requestId = useRef(0);

  const load = useCallback(async () => {
    const request = ++requestId.current;
    const isCurrent = () => request === requestId.current;
    const params = new URLSearchParams({ limit: String(PAGE_SIZE), offset: String(offset) });
    if (filters.label) params.set("label", filters.label);
    if (filters.kind) params.set("kind", filters.kind);
    if (filters.q) params.set("q", filters.q);
    if (filters.since) params.set("since", dateBoundary(filters.since, false));
    if (filters.until) params.set("until", dateBoundary(filters.until, true));

    setLoading(true);
    setItems(null);
    setError("");
    try {
      const result = await api<unknown>(`/history?${params}`);
      if (!Array.isArray(result) || !result.every(isHistoryItem)) {
        throw new Error("The history endpoint returned an invalid response.");
      }
      if (isCurrent()) setItems(result);
    } catch (requestError) {
      if (isCurrent()) setError(messageFor(requestError));
    } finally {
      if (isCurrent()) setLoading(false);
    }
  }, [filters, offset]);

  useEffect(() => {
    void load();
    return () => {
      requestId.current += 1;
    };
  }, [load]);

  function search(event: FormEvent) {
    event.preventDefault();
    if (draft.since && draft.until && draft.since > draft.until) {
      setFilterError("The start date must be on or before the end date.");
      return;
    }
    setFilterError("");
    setOffset(0);
    setFilters({ ...draft });
  }

  function clearFilters() {
    setDraft(emptyFilters);
    setFilters(emptyFilters);
    setOffset(0);
    setFilterError("");
  }

  async function remove(id: string) {
    if (!window.confirm("Delete this scan permanently? Linked identifiers and chains are updated.")) return;
    setDeletingId(id);
    setError("");
    try {
      await api(`/history/${id}`, { method: "DELETE" });
      await load();
    } catch (deleteError) {
      setError(messageFor(deleteError));
    } finally {
      setDeletingId("");
    }
  }

  return (
    <Layout dashboard>
      <PageHeader
        title="Scan history"
        description="Search and filter your saved results. Risk scores are triage signals, not probabilities; details open the evidence report."
        actions={<ButtonLink to="/scan" variant="secondary">Launch scanner</ButtonLink>}
      />

      <Card className="history-filter-panel">
        <form className="history-filters" onSubmit={search}>
          <label className="history-search-field">
            <span>Search previews</span>
            <input
              className="input"
              type="search"
              maxLength={100}
              placeholder="Search saved scan previews"
              value={draft.q}
              onChange={(event) => setDraft({ ...draft, q: event.target.value })}
            />
          </label>
          <label>
            <span>Result</span>
            <select className="input" value={draft.label} onChange={(event) => setDraft({ ...draft, label: event.target.value })}>
              <option value="">All results</option>
              {Object.entries(LABELS).map(([key, value]) => <option key={key} value={key}>{value.text}</option>)}
            </select>
          </label>
          <label>
            <span>Scan type</span>
            <select className="input" value={draft.kind} onChange={(event) => setDraft({ ...draft, kind: event.target.value })}>
              <option value="">All types</option>
              {["text", "url", "email", "image", "pdf", "document", "audio"].map((kind) => (
                <option key={kind} value={kind}>{kind}</option>
              ))}
            </select>
          </label>
          <label>
            <span>From date</span>
            <input className="input" type="date" value={draft.since} onChange={(event) => setDraft({ ...draft, since: event.target.value })} />
          </label>
          <label>
            <span>To date</span>
            <input className="input" type="date" value={draft.until} onChange={(event) => setDraft({ ...draft, until: event.target.value })} />
          </label>
          <div className="history-filter-actions">
            <Button type="submit">Apply filters</Button>
            <Button type="button" variant="secondary" onClick={clearFilters}>Clear</Button>
          </div>
        </form>
        {filterError && <p className="history-filter-error" role="alert">{filterError}</p>}
      </Card>

      {error && <p className="dashboard-error" role="alert">{error}</p>}
      <Card className="history-results">
        {loading ? (
          <p className="dashboard-empty" role="status">Loading saved scans...</p>
        ) : items?.length === 0 ? (
          <div className="dashboard-empty-state">
            <p>No saved scans match these filters.</p>
            <ButtonLink to="/scan" variant="secondary" size="sm">Run a scan</ButtonLink>
          </div>
        ) : items ? (
          <div className="history-table-wrap">
            <table className="history-table">
              <caption className="sr-only">Saved scans, newest first</caption>
              <thead>
                <tr>
                  <th scope="col">Result</th>
                  <th scope="col">Type</th>
                  <th scope="col">Risk score / 100</th>
                  <th scope="col">Date</th>
                  <th scope="col">Preview</th>
                  <th scope="col"><span className="sr-only">Actions</span></th>
                </tr>
              </thead>
              <tbody>
                {items.map((item) => (
                  <tr key={item.id}>
                    <td><StatusBadge variant={labelVariant(item.label)}>{LABELS[item.label].text}</StatusBadge></td>
                    <td>{item.kind}</td>
                    <td className="tabular-nums">{item.risk_score === null ? "Not reported" : `${Math.round(item.risk_score * 100)} / 100`}</td>
                    <td><time dateTime={item.created_at}>{dateLabel(item.created_at)}</time></td>
                    <td className="history-preview-cell">{item.input_preview}</td>
                    <td className="history-actions">
                      <Link className="history-detail-link" to={`/reports/${item.id}`}>Open details</Link>
                      <Button
                        variant="subtle"
                        size="sm"
                        onClick={() => void remove(item.id)}
                        disabled={deletingId === item.id}
                      >
                        {deletingId === item.id ? "Deleting..." : "Delete"}
                      </Button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <p className="dashboard-empty">History is unavailable.</p>
        )}
      </Card>

      <nav className="history-pagination" aria-label="History pages">
        <Button
          variant="secondary"
          onClick={() => setOffset(Math.max(0, offset - PAGE_SIZE))}
          disabled={loading || offset === 0}
        >
          Previous
        </Button>
        <span className="history-page-label">
          {items && items.length > 0 ? `Showing ${offset + 1}-${offset + items.length}` : "No results on this page"}
        </span>
        <Button
          variant="secondary"
          onClick={() => setOffset(offset + PAGE_SIZE)}
          disabled={loading || !items || items.length < PAGE_SIZE}
        >
          Next
        </Button>
      </nav>
    </Layout>
  );
}
