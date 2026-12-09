import { api, upload } from "./api";
import { Analysis, Extraction, ScanResult } from "./types";

export type FileMode = "image" | "pdf" | "document" | "audio";
export type AnalysisPath = "/analyze/text" | "/analyze/url" | "/analyze/email" | "/analyze/multimodal";

const labels = new Set<string>(["high_risk", "suspicious", "low_risk", "unable_to_determine"]);
const fileRules: Record<FileMode, { limit: number; extensions: string[]; mimeTypes: string[]; formats: string }> = {
  image: {
    limit: 8 * 1024 * 1024,
    extensions: [".png", ".jpg", ".jpeg", ".webp"],
    mimeTypes: ["image/png", "image/jpeg", "image/webp"],
    formats: "PNG, JPEG or WebP",
  },
  pdf: {
    limit: 10 * 1024 * 1024,
    extensions: [".pdf"],
    mimeTypes: ["application/pdf"],
    formats: "PDF",
  },
  document: {
    limit: 10 * 1024 * 1024,
    extensions: [".docx", ".txt"],
    mimeTypes: ["application/vnd.openxmlformats-officedocument.wordprocessingml.document", "text/plain"],
    formats: "DOCX or plain text",
  },
  audio: {
    limit: 25 * 1024 * 1024,
    extensions: [".wav", ".mp3", ".m4a", ".ogg", ".flac"],
    mimeTypes: ["audio/wav", "audio/x-wav", "audio/mpeg", "audio/mp3", "audio/mp4", "audio/ogg", "audio/flac", "audio/x-flac"],
    formats: "WAV, MP3, M4A, OGG or FLAC",
  },
};

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function isString(value: unknown): value is string {
  return typeof value === "string";
}

function isStringArray(value: unknown): value is string[] {
  return Array.isArray(value) && value.every(isString);
}

function isLabel(value: unknown): value is ScanResult["label"] {
  return isString(value) && labels.has(value);
}

function isScore(value: unknown): value is number | null {
  return value === null || (
    typeof value === "number" && Number.isFinite(value) && value >= 0 && value <= 1
  );
}

function isIndicator(value: unknown): boolean {
  return isRecord(value)
    && isString(value.id)
    && isString(value.category)
    && isString(value.description)
    && typeof value.weight === "number"
    && Number.isFinite(value.weight)
    && value.weight >= 0
    && value.weight <= 1
    && isString(value.evidence)
    && typeof value.strong === "boolean"
    && isString(value.kind);
}

function isScanResult(value: unknown): value is ScanResult {
  if (!isRecord(value) || !isRecord(value.scores)) return false;
  return isString(value.kind)
    && isLabel(value.label)
    && isScore(value.risk_score)
    && isString(value.confidence)
    && (value.confidence_note === undefined || isString(value.confidence_note))
    && isString(value.summary)
    && isScore(value.scores.rules)
    && isScore(value.scores.ml)
    && Array.isArray(value.indicators)
    && value.indicators.every(isIndicator)
    && isStringArray(value.inferences)
    && isStringArray(value.missing_evidence)
    && isStringArray(value.limitations)
    && isStringArray(value.notes)
    && isString(value.model_version);
}

function validDate(value: unknown): value is string {
  return isString(value) && !Number.isNaN(Date.parse(value));
}

export function isAnalysisResponse(value: unknown): value is Analysis {
  return isRecord(value)
    && (value.saved === undefined || typeof value.saved === "boolean")
    && isString(value.id)
    && isString(value.kind)
    && isLabel(value.label)
    && isScore(value.risk_score)
    && validDate(value.created_at)
    && isScanResult(value.result);
}

export function isExtractionResponse(value: unknown): value is Extraction {
  return isRecord(value)
    && typeof value.source === "string"
    && ["image", "pdf", "audio", "document"].includes(value.source)
    && isString(value.text)
    && typeof value.text_chars === "number"
    && Number.isInteger(value.text_chars)
    && value.text_chars >= 0
    && isStringArray(value.warnings)
    && isStringArray(value.flags)
    && isStringArray(value.qr_urls)
    && (value.ocr_confidence === null || isScore(value.ocr_confidence))
    && (value.page_count === null || (typeof value.page_count === "number" && Number.isInteger(value.page_count) && value.page_count >= 0))
    && typeof value.truncated === "boolean"
    && (value.language === null || isString(value.language))
    && isString(value.engine);
}

export function isHttpUrl(value: string): boolean {
  try {
    const parsed = new URL(value.trim());
    return (parsed.protocol === "https:" || parsed.protocol === "http:") && Boolean(parsed.hostname);
  } catch {
    return false;
  }
}

export function validateSelectedFile(file: File, mode: FileMode): string | null {
  const rule = fileRules[mode];
  if (file.size === 0) return "The selected file is empty.";
  if (file.size > rule.limit) return `The file exceeds the ${Math.floor(rule.limit / (1024 * 1024))} MB limit.`;

  const extension = file.name.toLowerCase().slice(file.name.lastIndexOf("."));
  const knownExtension = rule.extensions.includes(extension);
  const knownMime = rule.mimeTypes.includes(file.type.toLowerCase());
  if (!knownExtension && !knownMime) return `Choose a ${rule.formats} file.`;
  return null;
}

export async function analyzeContent(path: AnalysisPath, payload: Record<string, unknown>): Promise<Analysis> {
  const value = await api<unknown>(path, { method: "POST", body: JSON.stringify(payload) });
  if (!isAnalysisResponse(value)) throw new Error("The analysis service returned an invalid response.");
  return value;
}

export async function extractFile(mode: FileMode, file: File): Promise<Extraction> {
  const value = await upload<unknown>(`/extract/${mode}`, file);
  if (!isExtractionResponse(value)) throw new Error("The extraction service returned an invalid response.");
  return value;
}
