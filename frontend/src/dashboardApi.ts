import { api } from "./api";
import { ScanResult } from "./types";

export interface DashboardData {
  total_scans: number;
  by_label: Partial<Record<ScanResult["label"], number>>;
  daily: { date: string; scans: number }[];
  entities: number;
  chains: number;
  likely_coordinated: number;
  history_saved: boolean;
}

const labels = new Set<string>([
  "high_risk",
  "suspicious",
  "low_risk",
  "unable_to_determine",
]);

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function isCount(value: unknown): value is number {
  return typeof value === "number" && Number.isInteger(value) && value >= 0;
}

export function isDashboardData(value: unknown): value is DashboardData {
  if (!isRecord(value) || !isRecord(value.by_label) || !Array.isArray(value.daily)) return false;
  return isCount(value.total_scans)
    && Object.entries(value.by_label).every(([label, count]) => (
      labels.has(label) && isCount(count)
    ))
    && value.daily.every((entry) => (
      isRecord(entry)
      && typeof entry.date === "string"
      && !Number.isNaN(Date.parse(`${entry.date}T00:00:00`))
      && isCount(entry.scans)
    ))
    && isCount(value.entities)
    && isCount(value.chains)
    && isCount(value.likely_coordinated)
    && typeof value.history_saved === "boolean";
}

export async function fetchDashboardData(): Promise<DashboardData> {
  const result = await api<unknown>("/dashboard");
  if (!isDashboardData(result)) {
    throw new Error("The dashboard endpoint returned an invalid response.");
  }
  return result;
}
