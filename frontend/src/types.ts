export interface Indicator {
  id: string;
  category: string;
  description: string;
  weight: number;
  evidence: string;
  strong: boolean;
  kind: string;
}
export interface ScanResult {
  kind: string;
  label: "high_risk" | "suspicious" | "low_risk" | "unable_to_determine";
  risk_score: number | null;
  confidence: string;
  confidence_note?: string;
  summary: string;
  scores: { rules: number | null; ml: number | null };
  indicators: Indicator[];
  inferences: string[];
  missing_evidence: string[];
  limitations: string[];
  notes: string[];
  model_version: string;
}
export interface Analysis {
  id: string;
  kind: string;
  label: ScanResult["label"];
  risk_score: number | null;
  created_at: string;
  result: ScanResult;
}
export interface HistoryItem {
  id: string;
  kind: string;
  label: ScanResult["label"];
  risk_score: number | null;
  input_preview: string;
  created_at: string;
}
export const LABELS: Record<ScanResult["label"], { text: string; cls: string }> = {
  high_risk: { text: "High risk", cls: "bg-red-500/15 text-red-300 border-red-500/40" },
  suspicious: { text: "Suspicious", cls: "bg-amber-500/15 text-amber-300 border-amber-500/40" },
  low_risk: { text: "Low risk (not proof of safety)", cls: "bg-emerald-500/15 text-emerald-300 border-emerald-500/40" },
  unable_to_determine: { text: "Unable to determine", cls: "bg-slate-500/15 text-slate-300 border-slate-500/40" },
};

export interface Extraction {
  source: "image" | "pdf" | "audio";
  text: string;
  text_chars: number;
  warnings: string[];
  flags: string[];
  qr_urls: string[];
  ocr_confidence: number | null;
  page_count: number | null;
  truncated: boolean;
  language: string | null;
  engine: string;
}
