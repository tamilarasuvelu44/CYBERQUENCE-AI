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
  saved?: boolean;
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
  source: "image" | "pdf" | "audio" | "document";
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

export interface GraphNode { id: string; type: string; label: string; risk?: number | null; verdict?: string }
export interface GraphEdge { source: string; target: string; relation: string; status?: string; basis?: string }
export interface GraphData { nodes: GraphNode[]; edges: GraphEdge[]; hubs: { type: string; value: string; events: number }[]; components: number; legend?: { status: Record<string, string> } }
export interface Dimension {
  id: string; label: string; severity: string; likelihood: string; what_could_happen: string; uncertainty: string[];
  supporting: { id: string; description: string; evidence: string; strong: boolean }[];
}
export interface Consequence { dimensions: Dimension[]; overall: { severity: string; likelihood: string }; disclaimer: string }
export interface Safety {
  actions: { id: string; text: string; why: string; urgency: string }[];
  if_already_acted: { if: string; do: string }[];
  reporting: { name: string; when: string; how: string; url: string }[];
  never_automatic: string;
}
export interface ChainLink { a: string; b: string; strength: string; reasons: string[] }
export interface Chain {
  id: string; status: string; event_ids: string[]; links: ChainLink[]; caveat: string;
  events: { id: string; kind: string; label: string; risk: number | null; preview: string; created_at: string }[];
  shared_identifiers: { type: string; value: string; events: number }[]; common_indicators: string[];
  individual_max_score: number; connected_score: number; span_days: number; channels: string[];
}
export interface Report {
  analysis_id: string; kind: string; created_at: string; engine: string;
  verdict: { label: ScanResult["label"]; label_text: string; risk_score: number | null; summary: string; what_it_means: string };
  findings: { type: string; statement: string; evidence: string; strength: string }[];
  assumptions: string[]; missing_evidence: string[]; limitations: string[];
  uncertainty: { confidence: string; confidence_basis: string; signals: string; notes: string[] };
  identity: { relationships: { org: string; contact_type: string; contact: string; status: string; basis: string }[] };
  consequence: Consequence | null; safety: Safety | null; chain: Chain | null;
}
