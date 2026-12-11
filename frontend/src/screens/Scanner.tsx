"use client";

import { FormEvent, useEffect, useRef, useState } from "react";
import { Link } from "../routerCompat";
import FileUploadField from "../components/FileUploadField";
import Layout from "../components/Layout";
import { Button, Card, PageHeader, StatusBadge } from "../components/ui";
import ResultCard from "../components/ResultCard";
import MultiScanWorkspace from "./MultiScanWorkspace";
import { Analysis, Extraction, LABELS } from "../types";
import { upload } from "../api";
import { AnalysisPath, FileMode, analyzeContent, extractFile, isHttpUrl, validateSelectedFile } from "../scannerApi";
import "./Scanner.css";

type TextMode = "text" | "url" | "email";
type Mode = TextMode | FileMode | "multi";
type OcrReport = { ocr_status: string; ocr_engine: string; extracted_text: string; detected_urls: string[]; suspicious_keywords: string[]; threat_type: string; risk_level: string; risk_score: number | null; confidence: string; explanation: string; recommendations: string[]; processing_time_seconds: number; analysis: Analysis | null };

const TEXT_MODES: Record<TextMode, {
  label: string;
  path: AnalysisPath;
  field: "text" | "url" | "raw";
  hint: string;
  rows: number;
  max: number;
  placeholder: string;
}> = {
  text: {
    label: "Text analyzer",
    path: "/analyze/text",
    field: "text",
    hint: "Paste a message or transcript you received.",
    rows: 7,
    max: 10000,
    placeholder: "Paste the message or transcript to analyze.",
  },
  url: {
    label: "URL scanner",
    path: "/analyze/url",
    field: "url",
    hint: "Paste a link. It is analyzed offline and never opened.",
    rows: 1,
    max: 2048,
    placeholder: "https://example.com",
  },
  email: {
    label: "Email",
    path: "/analyze/email",
    field: "raw",
    hint: "Paste the full email, including headers if available (Gmail: More > Show original).",
    rows: 12,
    max: 200000,
    placeholder: "Paste the email content and headers.",
  },
};

const FILE_MODES: Record<FileMode, { label: string; accept: string; hint: string }> = {
  image: {
    label: "Screenshot analyzer",
    accept: ".png,.jpg,.jpeg,.webp",
    hint: "PNG, JPEG or WebP, up to 8 MB. OCR reads text and QR codes are decoded; nothing is opened.",
  },
  pdf: {
    label: "PDF",
    accept: ".pdf",
    hint: "PDF up to 10 MB and 30 pages. Password-protected PDFs are refused; the file is never run.",
  },
  document: {
    label: "DOCX / TXT",
    accept: ".docx,.txt",
    hint: "Word DOCX or plain text, up to 10 MB. Macros and embedded content are never run.",
  },
  audio: {
    label: "Audio",
    accept: ".wav,.mp3,.m4a,.ogg,.flac",
    hint: "WAV, MP3, M4A, OGG or FLAC up to 25 MB / 10 minutes. First use may download the speech model.",
  },
};

const PRIMARY_MODES: { id: Mode; label: string }[] = [
  { id: "url", label: "URL scanner" },
  { id: "text", label: "Text analyzer" },
  { id: "image", label: "Screenshot analyzer" },
  { id: "multi", label: "Multi-scan" },
];

const EXTRA_MODES: FileMode[] = ["pdf", "document", "audio"];

function isTextMode(mode: Mode): mode is TextMode {
  return mode === "text" || mode === "url" || mode === "email";
}

function isFileMode(mode: Mode): mode is FileMode {
  return mode === "image" || mode === "pdf" || mode === "document" || mode === "audio";
}

function messageFor(error: unknown) {
  return error instanceof Error ? error.message : "The request failed unexpectedly.";
}

function resultVariant(label: Analysis["label"]): "success" | "warning" | "critical" | "neutral" {
  if (label === "high_risk") return "critical";
  if (label === "suspicious") return "warning";
  if (label === "low_risk") return "success";
  return "neutral";
}

export default function Scanner() {
  const [mode, setMode] = useState<Mode>("text");
  const [otherModesOpen, setOtherModesOpen] = useState(false);
  const [value, setValue] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [extraction, setExtraction] = useState<Extraction | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [fieldError, setFieldError] = useState("");
  const [fileError, setFileError] = useState("");
  const [result, setResult] = useState<Analysis | null>(null);
  const urlRef = useRef<HTMLInputElement>(null);
  const contentRef = useRef<HTMLTextAreaElement>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [ocrReport, setOcrReport] = useState<OcrReport | null>(null);

  const textConfig = isTextMode(mode) ? TEXT_MODES[mode] : null;
  const fileMode = isFileMode(mode) ? mode : null;
  const fileConfig = fileMode ? FILE_MODES[fileMode] : null;

  useEffect(() => {
    if (!file || mode !== "image") {
      setPreviewUrl(null);
      return;
    }
    const url = URL.createObjectURL(file);
    setPreviewUrl(url);
    return () => URL.revokeObjectURL(url);
  }, [file, mode]);

  function selectMode(next: Mode) {
    setMode(next);
    setValue("");
    setFile(null);
    setExtraction(null);
    setResult(null);
    setOcrReport(null);
    setError("");
    setFieldError("");
    setFileError("");
    if (next === "email" || next === "pdf" || next === "document" || next === "audio") setOtherModesOpen(true);
  }

  async function runAnalysis(action: () => Promise<Analysis>) {
    setError("");
    setResult(null);
    setOcrReport(null);
    setBusy(true);
    try {
      setResult(await action());
    } catch (requestError) {
      setError(messageFor(requestError));
    } finally {
      setBusy(false);
    }
  }

  async function analyzeScreenshot() {
    if (!file || mode !== "image") return;
    setBusy(true); setError(""); setResult(null); setOcrReport(null); setExtraction(null);
    try {
      const report = await upload<OcrReport>("/extract/ocr/analyze", file);
      setOcrReport(report);
      window.dispatchEvent(new CustomEvent("cyberquence:scan-context", { detail: {
        label: report.threat_type,
        risk_score: report.risk_score,
        summary: report.explanation.slice(0, 1200),
        evidence: (report.detected_urls.length ? report.detected_urls : report.suspicious_keywords).slice(0, 5),
        recommendations: report.recommendations.slice(0, 5),
      } }));
      if (report.analysis) setResult(report.analysis);
      setValue(report.extracted_text);
    } catch (requestError) { setError(messageFor(requestError)); }
    finally { setBusy(false); }
  }

  function validateTextField() {
    if (!value.trim()) {
      setFieldError(mode === "url" ? "Enter a URL to analyze." : "Enter content to analyze.");
    } else if (mode === "url" && !isHttpUrl(value)) {
      setFieldError("Enter a complete HTTP or HTTPS URL.");
    } else {
      setFieldError("");
    }
  }

  function submitText(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!isTextMode(mode)) return;
    const input = value.trim();
    if (!input) {
      setFieldError(mode === "url" ? "Enter a URL to analyze." : "Enter content to analyze.");
      if (mode === "url") urlRef.current?.focus();
      else contentRef.current?.focus();
      return;
    }
    if (mode === "url" && !isHttpUrl(input)) {
      setFieldError("Enter a complete HTTP or HTTPS URL.");
      urlRef.current?.focus();
      return;
    }
    setFieldError("");
    const payload = { [TEXT_MODES[mode].field]: mode === "url" ? input : value };
    void runAnalysis(() => analyzeContent(TEXT_MODES[mode].path, payload));
  }

  function selectFile(next: File | null) {
    if (!fileMode) return;
    setError("");
    setFileError("");
    setExtraction(null);
    setResult(null);
    setValue("");
    if (!next) {
      setFile(null);
      return;
    }
    const validationError = validateSelectedFile(next, fileMode);
    if (validationError) {
      setFile(null);
      setFileError(validationError);
      return;
    }
    setFile(next);
  }

  async function extract(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!file || !fileMode) return;
    setError("");
    setFieldError("");
    setResult(null);
    setBusy(true);
    try {
      const extracted = await extractFile(fileMode, file);
      setExtraction(extracted);
      setValue(extracted.text);
      if (extracted.text.length > 20000) {
        setFieldError("Shorten the extracted text to 20,000 characters or fewer before analysis.");
      }
    } catch (requestError) {
      setError(messageFor(requestError));
    } finally {
      setBusy(false);
    }
  }

  async function analyzeExtracted() {
    if (!extraction) return;
    if (value.length > 20000) {
      setFieldError("Shorten the extracted text to 20,000 characters or fewer before analysis.");
      return;
    }
    if (!value.trim() && extraction.qr_urls.length === 0) {
      setFieldError("There is no extracted text or QR content to analyze.");
      return;
    }
    setError("");
    setFieldError("");
    setResult(null);
    setBusy(true);
    try {
      const analysis = await analyzeContent("/analyze/multimodal", {
        source: extraction.source,
        text: value,
        flags: extraction.flags,
        qr_urls: extraction.qr_urls,
        ocr_confidence: extraction.ocr_confidence,
        language: extraction.language,
      });
      setResult(analysis);
    } catch (requestError) {
      setError(messageFor(requestError));
    } finally {
      setBusy(false);
    }
  }

  return (
    <Layout>
      <div className="scanner-page">
        <PageHeader
          title="Threat scanner"
          description="Submit suspicious content for evidence-led analysis. URLs are not opened and uploaded files are processed, then discarded."
        />

        <nav className="scanner-mode-picker" aria-label="Choose an analysis type">
          <div className="scanner-mode-primary">
            {PRIMARY_MODES.map((item) => (
              <button
                type="button"
                key={item.id}
                className="scanner-mode-button"
                aria-pressed={mode === item.id}
                disabled={busy}
                onClick={() => selectMode(item.id)}
              >
                {item.label}
              </button>
            ))}
          </div>
          <div className="scanner-mode-more">
            <Button
              variant="subtle"
              aria-expanded={otherModesOpen}
              aria-controls="scanner-extra-modes"
              disabled={busy}
              onClick={() => setOtherModesOpen((open) => !open)}
            >
              {otherModesOpen ? "Hide other inputs" : "More input types"}
            </Button>
            {otherModesOpen && (
              <div id="scanner-extra-modes" className="scanner-mode-secondary">
                <button
                  type="button"
                  className="scanner-mode-button"
                  aria-pressed={mode === "email"}
                  disabled={busy}
                  onClick={() => selectMode("email")}
                >
                  Email
                </button>
                {EXTRA_MODES.map((extra) => (
                  <button
                    type="button"
                    key={extra}
                    className="scanner-mode-button"
                    aria-pressed={mode === extra}
                    disabled={busy}
                    onClick={() => selectMode(extra)}
                  >
                    {FILE_MODES[extra].label}
                  </button>
                ))}
              </div>
            )}
          </div>
        </nav>

        {mode === "multi" ? (
          <MultiScanWorkspace />
        ) : textConfig && (
          <Card className="scanner-form-card">
            <div className="scanner-card-heading">
              <div>
                <h2>{textConfig.label}</h2>
                <p>{textConfig.hint}</p>
              </div>
            </div>
            <form className="scanner-form" onSubmit={submitText} noValidate>
              <label className="scanner-field-label" htmlFor="scanner-content">
                {mode === "url" ? "URL to analyze" : mode === "email" ? "Email content" : "Message or transcript"}
              </label>
              {mode === "url" ? (
                <input
                  ref={urlRef}
                  id="scanner-content"
                  className="input scanner-url-input"
                  type="url"
                  inputMode="url"
                  autoComplete="url"
                  maxLength={textConfig.max}
                  value={value}
                  required
                  disabled={busy}
                  aria-invalid={Boolean(fieldError)}
                  aria-describedby={`scanner-content-help${fieldError ? " scanner-content-error" : ""}`}
                  onChange={(event) => {
                    setValue(event.target.value);
                    setFieldError("");
                  }}
                  onBlur={validateTextField}
                  placeholder={textConfig.placeholder}
                />
              ) : (
                <textarea
                  ref={contentRef}
                  id="scanner-content"
                  className="input scanner-textarea"
                  rows={textConfig.rows}
                  maxLength={textConfig.max}
                  value={value}
                  required
                  disabled={busy}
                  aria-invalid={Boolean(fieldError)}
                  aria-describedby={`scanner-content-help${fieldError ? " scanner-content-error" : ""}`}
                  onChange={(event) => {
                    setValue(event.target.value);
                    setFieldError("");
                  }}
                  onBlur={validateTextField}
                  placeholder={textConfig.placeholder}
                />
              )}
              <div className="scanner-field-meta">
                <p className="scanner-field-help" id="scanner-content-help">
                  {mode === "url" ? "Only HTTP and HTTPS URLs are accepted. The address is never visited." : `Up to ${textConfig.max.toLocaleString()} characters.`}
                </p>
                <span className="scanner-character-count">{value.length.toLocaleString()} / {textConfig.max.toLocaleString()}</span>
              </div>
              {fieldError && <p className="scanner-field-error" id="scanner-content-error" role="alert">{fieldError}</p>}

              {mode !== "url" && (
                <div className="scanner-example-row">
                  <p className="scanner-field-help">Example content is sent to the same live analysis service as any other input.</p>
                  <Button
                    variant="secondary"
                    size="sm"
                    disabled={busy}
                    onClick={() => {
                      setValue(mode === "email"
                        ? 'From: "SBI Support" <alerts@secure-mail-help.top>\nSubject: Account verification required\nYour account will be suspended. Share the OTP to verify immediately.'
                        : "Urgent: Your account will be suspended today. Share your OTP immediately to verify and unlock it.");
                      setFieldError("");
                      setResult(null);
                      setError("");
                    }}
                  >
                    Insert example
                  </Button>
                </div>
              )}

              <div className="scanner-form-actions">
                <Button
                  type="button"
                  variant="secondary"
                  disabled={busy || !value}
                  onClick={() => {
                    setValue("");
                    setFieldError("");
                    setError("");
                    setResult(null);
                  }}
                >
                  Clear
                </Button>
                <Button type="submit" disabled={busy}>
                  {busy ? "Analyzing..." : "Analyze content"}
                </Button>
              </div>
            </form>
          </Card>
        )}

        {fileConfig && fileMode && (
          <Card className="scanner-form-card">
            <div className="scanner-card-heading">
              <div>
                <h2>{fileConfig.label}</h2>
                <p>Only submitted content is processed. Files are discarded after extraction.</p>
              </div>
            </div>
            <form className="scanner-form" onSubmit={extract}>
              <FileUploadField
                id="scanner-file"
                label={fileMode === "image" ? "Select screenshot or image" : `Select ${fileConfig.label.toLowerCase()} file`}
                helpText={fileConfig.hint}
                accept={fileConfig.accept}
                file={file}
                disabled={busy}
                error={fileError}
                previewUrl={previewUrl}
                onFileChange={selectFile}
              />
              {error && <p className="scanner-form-error" role="alert">{error}</p>}
              <div className="scanner-form-actions">
                {fileMode === "image" && <Button type="button" variant="secondary" disabled={busy || !file} onClick={() => void analyzeScreenshot()}>{busy ? "Analyzing screenshot…" : "Analyze screenshot and generate report"}</Button>}
                <Button type="submit" disabled={busy || !file}>
                  {busy ? (fileMode === "image" ? "Reading screenshot..." : fileMode === "audio" ? "Transcribing audio..." : "Extracting content...") : extraction ? "Extract again" : fileMode === "image" ? "Read screenshot text" : "Extract content"}
                </Button>
              </div>
              {busy && (
                <p className="scanner-progress" role="status">
                  {fileMode === "image" ? "OCR and QR extraction are running. No result is assumed until analysis completes." : "The submitted file is being processed."}
                </p>
              )}
            </form>
          </Card>
        )}

        {error && textConfig && <p className="scanner-form-error scanner-request-error" role="alert">{error}</p>}

        {ocrReport && <Card className="scanner-extraction-card">
          <div className="scanner-card-heading"><div><h2>Screenshot analysis report</h2><p>Findings are generated from OCR, QR decoding, and the existing threat analysis pipeline.</p></div><StatusBadge variant={ocrReport.risk_level === "CRITICAL" || ocrReport.risk_level === "HIGH" ? "critical" : ocrReport.risk_level === "MEDIUM" ? "warning" : "neutral"}>{ocrReport.risk_level}</StatusBadge></div>
          <div className="scanner-extraction-meta"><span>OCR: {ocrReport.ocr_status}</span><span>Engine: {ocrReport.ocr_engine}</span><span>Processing: {ocrReport.processing_time_seconds.toFixed(2)}s</span><span>Confidence: {ocrReport.confidence}</span>{ocrReport.risk_score !== null && <span>Risk score: {(ocrReport.risk_score * 100).toFixed(0)}%</span>}</div>
          <p>{ocrReport.explanation}</p>
          {ocrReport.extracted_text && <><label className="scanner-field-label" htmlFor="ocr-report-text">Extracted text</label><textarea id="ocr-report-text" className="input scanner-textarea scanner-extracted-text" rows={7} readOnly value={ocrReport.extracted_text} /><Button variant="secondary" size="sm" onClick={() => void navigator.clipboard.writeText(ocrReport.extracted_text)}>Copy extracted text</Button></>}
          {ocrReport.detected_urls.length > 0 && <div className="scanner-qr-content"><p>Detected URLs (not opened)</p><ul>{ocrReport.detected_urls.map((url) => <li key={url}><code>{url}</code></li>)}</ul></div>}
          {ocrReport.suspicious_keywords.length > 0 && <p><strong>Observed keywords:</strong> {ocrReport.suspicious_keywords.join(", ")}</p>}
          <h3>Recommended safety actions</h3><ul>{ocrReport.recommendations.map((item, index) => <li key={index}>{item}</li>)}</ul>
          {ocrReport.ocr_status === "no_text" && <p className="scanner-inline-warning">No readable text or QR content was found. That is not a safe verdict.</p>}
        </Card>}

        {extraction && (
          <Card className="scanner-extraction-card">
            <div className="scanner-card-heading">
              <div>
                <h2>Review extracted content</h2>
                <p>Correct extraction mistakes before sending the content for analysis.</p>
              </div>
            </div>
            <div className="scanner-extraction-meta">
              <span>Engine: {extraction.engine}</span>
              {extraction.ocr_confidence !== null && <span>OCR confidence: {(extraction.ocr_confidence * 100).toFixed(0)}%</span>}
              {extraction.page_count !== null && <span>{extraction.page_count} page(s)</span>}
              {extraction.language && <span>Language: {extraction.language}</span>}
              <span>{extraction.text_chars.toLocaleString()} characters</span>
            </div>
            {extraction.truncated && <p className="scanner-inline-warning">The extracted content was truncated by the processing limit.</p>}
            {extraction.warnings.map((warning) => <p className="scanner-inline-warning" key={warning}>{warning}</p>)}
            {extraction.flags.length > 0 && (
              <p className="scanner-inline-warning">File-level findings: {extraction.flags.join(", ")}. These are detection flags; file content was not executed.</p>
            )}
            {extraction.qr_urls.length > 0 && (
              <div className="scanner-qr-content">
                <p>QR code content (not opened)</p>
                <ul>{extraction.qr_urls.map((qrUrl) => <li key={qrUrl}><code>{qrUrl}</code></li>)}</ul>
              </div>
            )}
            <label className="scanner-field-label" htmlFor="scanner-extracted-content">
              Extracted text
            </label>
            <textarea
              id="scanner-extracted-content"
              className="input scanner-textarea scanner-extracted-text"
              rows={9}
              maxLength={20000}
              value={value}
              disabled={busy}
              aria-invalid={Boolean(fieldError)}
              aria-describedby={`scanner-extracted-help${fieldError ? " scanner-extracted-error" : ""}`}
              onChange={(event) => {
                setValue(event.target.value);
                setFieldError("");
                setResult(null);
              }}
            />
            <div className="scanner-field-meta">
              <p className="scanner-field-help" id="scanner-extracted-help">Only this reviewed text, extracted flags, and QR contents are submitted.</p>
              <span className="scanner-character-count">{value.length.toLocaleString()} / 20,000</span>
            </div>
            {value.length > 20000 && <p className="scanner-field-error" role="alert">Shorten the extracted text to 20,000 characters or fewer.</p>}
            {!value.trim() && extraction.qr_urls.length === 0 && (
              <p className="scanner-inline-warning">No text or QR content was extracted. There is nothing to analyze yet.</p>
            )}
            {fieldError && <p className="scanner-field-error" id="scanner-extracted-error" role="alert">{fieldError}</p>}
            <div className="scanner-form-actions">
              <Button
                onClick={() => void analyzeExtracted()}
                disabled={busy || value.length > 20000 || (!value.trim() && extraction.qr_urls.length === 0)}
              >
                {busy ? "Analyzing extracted content..." : "Analyze reviewed content"}
              </Button>
            </div>
          </Card>
        )}

        {result && (
          <section className="scanner-analysis-output" aria-labelledby="scanner-result-title">
            <div className="scanner-results-heading">
              <div>
                <h2 id="scanner-result-title">Analysis result</h2>
                <p>The classification and evidence below come from the backend analysis response.</p>
              </div>
              <StatusBadge variant={resultVariant(result.result.label)}>{LABELS[result.result.label].text}</StatusBadge>
            </div>
            {result.saved === false ? (
              <p className="scanner-save-notice">History saving is off, so this result was not stored. It will not appear in scan history.</p>
            ) : (
              <p className="scanner-report-link"><Link to={`/reports/${result.id}`}>Open the full evidence report</Link></p>
            )}
            <ResultCard r={result.result} />
          </section>
        )}
      </div>
    </Layout>
  );
}
