"use client";

import { FormEvent, useEffect, useRef, useState } from "react";
import { Link } from "../routerCompat";
import FileUploadField from "../components/FileUploadField";
import ResultCard from "../components/ResultCard";
import { Button, Card, StatusBadge } from "../components/ui";
import { analyzeContent, extractFile, isHttpUrl, validateSelectedFile } from "../scannerApi";
import { Analysis, Extraction } from "../types";

type MultiKey = "url" | "text" | "image";
type MultiState = "running" | "ready" | "complete" | "error";

interface MultiResult {
  key: MultiKey;
  title: string;
  state: MultiState;
  analysis?: Analysis;
  extraction?: Extraction;
  error?: string;
}

type MultiJob =
  | { key: "url" | "text"; title: string; run: () => Promise<Analysis> }
  | { key: "image"; title: string; run: () => Promise<Extraction> };

function messageFor(error: unknown) {
  return error instanceof Error ? error.message : "The request failed unexpectedly.";
}

function badgeVariant(state: MultiState): "success" | "warning" | "critical" | "neutral" {
  if (state === "complete") return "success";
  if (state === "ready") return "warning";
  if (state === "error") return "critical";
  return "neutral";
}

function stateLabel(state: MultiState) {
  if (state === "running") return "In progress";
  if (state === "ready") return "Review screenshot";
  if (state === "complete") return "Complete";
  return "Could not analyze";
}

export default function MultiScanWorkspace() {
  const [url, setUrl] = useState("");
  const [text, setText] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [urlError, setUrlError] = useState("");
  const [fileError, setFileError] = useState("");
  const [formError, setFormError] = useState("");
  const [imageError, setImageError] = useState("");
  const [imageText, setImageText] = useState("");
  const [rows, setRows] = useState<MultiResult[]>([]);
  const [submitting, setSubmitting] = useState(false);
  const [analyzingImage, setAnalyzingImage] = useState(false);
  const formErrorRef = useRef<HTMLParagraphElement>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);

  useEffect(() => {
    if (!file) {
      setPreviewUrl(null);
      return;
    }
    const url = URL.createObjectURL(file);
    setPreviewUrl(url);
    return () => URL.revokeObjectURL(url);
  }, [file]);

  useEffect(() => {
    if (formError) formErrorRef.current?.focus();
  }, [formError]);

  function updateRow(key: MultiKey, update: Partial<MultiResult>) {
    setRows((current) => current.map((row) => row.key === key ? { ...row, ...update } : row));
  }

  function handleUrlChange(value: string) {
    setUrl(value);
    setUrlError("");
    setFormError("");
    setRows((current) => current.filter((row) => row.key !== "url"));
  }

  function handleTextChange(value: string) {
    setText(value);
    setFormError("");
    setRows((current) => current.filter((row) => row.key !== "text"));
  }

  function handleFileChange(next: File | null) {
    setFileError("");
    setImageError("");
    setFormError("");
    setRows((current) => current.filter((row) => row.key !== "image"));
    if (!next) {
      setFile(null);
      setImageText("");
      return;
    }
    const validationError = validateSelectedFile(next, "image");
    if (validationError) {
      setFile(null);
      setImageText("");
      setFileError(validationError);
      return;
    }
    setFile(next);
    setImageText("");
  }

  function validateUrl() {
    const value = url.trim();
    setUrlError(value && !isHttpUrl(value) ? "Enter a complete HTTP or HTTPS URL." : "");
  }

  async function submit(event: FormEvent) {
    event.preventDefault();
    setFormError("");
    setImageError("");

    const jobs: MultiJob[] = [];
    const submittedUrl = url.trim();
    const submittedText = text.trim();
    let invalidUrl = false;

    if (submittedUrl) {
      if (isHttpUrl(submittedUrl)) {
        jobs.push({
          key: "url",
          title: "URL",
          run: () => analyzeContent("/analyze/url", { url: submittedUrl }),
        });
        setUrlError("");
      } else {
        invalidUrl = true;
        setUrlError("Enter a complete HTTP or HTTPS URL.");
      }
    }
    if (submittedText) {
      jobs.push({
        key: "text",
        title: "Message",
        run: () => analyzeContent("/analyze/text", { text: submittedText }),
      });
    }
    if (file) {
      const submittedFile = file;
      jobs.push({
        key: "image",
        title: "Screenshot",
        run: () => extractFile("image", submittedFile),
      });
    }

    if (jobs.length === 0) {
      setFormError(invalidUrl
        ? "Correct the URL or add another input before starting."
        : "Add a URL, message, or screenshot before starting.");
      return;
    }

    setRows(jobs.map((job) => ({ key: job.key, title: job.title, state: "running" })));
    setSubmitting(true);
    await Promise.all(jobs.map(async (job) => {
      try {
        if (job.key === "image") {
          const extraction = await job.run();
          setImageText(extraction.text);
          updateRow("image", { state: "ready", extraction });
        } else {
          const analysis = await job.run();
          updateRow(job.key, { state: "complete", analysis });
        }
      } catch (error) {
        updateRow(job.key, { state: "error", error: messageFor(error) });
      }
    }));
    setSubmitting(false);
  }

  async function analyzeScreenshot() {
    const extraction = rows.find((row) => row.key === "image")?.extraction;
    if (!extraction) return;
    if (imageText.length > 20000) {
      setImageError("Shorten the extracted text to 20,000 characters or fewer before analyzing.");
      return;
    }
    if (!imageText.trim() && extraction.qr_urls.length === 0) {
      setImageError("There is no extracted text or QR content to analyze.");
      return;
    }

    setImageError("");
    setAnalyzingImage(true);
    try {
      const analysis = await analyzeContent("/analyze/multimodal", {
        source: extraction.source,
        text: imageText,
        flags: extraction.flags,
        qr_urls: extraction.qr_urls,
        ocr_confidence: extraction.ocr_confidence,
        language: extraction.language,
      });
      updateRow("image", { state: "complete", analysis });
    } catch (error) {
      setImageError(messageFor(error));
    } finally {
      setAnalyzingImage(false);
    }
  }

  const imageRow = rows.find((row) => row.key === "image");

  return (
    <div className="scanner-multi-workspace">
      <Card className="scanner-form-card">
        <div className="scanner-card-heading">
          <div>
            <h2>Submit inputs for separate analysis</h2>
            <p>Each input follows its existing analysis flow. No combined score is produced.</p>
          </div>
        </div>
        <form className="scanner-multi-form" onSubmit={submit}>
          <div className="scanner-multi-fields">
            <div className="scanner-field">
              <label className="scanner-field-label" htmlFor="multi-url">URL</label>
              <input
                id="multi-url"
                className="input scanner-url-input"
                type="url"
                inputMode="url"
                autoComplete="url"
                maxLength={2048}
                value={url}
                disabled={submitting || analyzingImage}
                aria-invalid={Boolean(urlError)}
                aria-describedby={urlError ? "multi-url-error" : "multi-url-help"}
                onChange={(event) => handleUrlChange(event.target.value)}
                onBlur={validateUrl}
                placeholder="https://example.com"
              />
              <p className="scanner-field-help" id="multi-url-help">The submitted URL is analyzed without opening it.</p>
              {urlError && <p className="scanner-field-error" id="multi-url-error" role="alert">{urlError}</p>}
            </div>

            <div className="scanner-field">
              <label className="scanner-field-label" htmlFor="multi-text">Suspicious message</label>
              <textarea
                id="multi-text"
                className="input scanner-textarea"
                rows={5}
                maxLength={10000}
                value={text}
                disabled={submitting || analyzingImage}
                aria-describedby="multi-text-help"
                onChange={(event) => handleTextChange(event.target.value)}
                placeholder="Paste the message or text you want analyzed."
              />
              <div className="scanner-field-meta">
                <p className="scanner-field-help" id="multi-text-help">Up to 10,000 characters.</p>
                <span className="scanner-character-count">{text.length.toLocaleString()} / 10,000</span>
              </div>
            </div>

            <div className="scanner-multi-upload">
              <FileUploadField
                id="multi-screenshot"
                label="Screenshot"
                helpText="PNG, JPEG or WebP, up to 8 MB. OCR and QR extraction run before you review the extracted text."
                accept=".png,.jpg,.jpeg,.webp"
                file={file}
                disabled={submitting || analyzingImage}
                error={fileError}
                previewUrl={previewUrl}
                onFileChange={handleFileChange}
              />
            </div>
          </div>

          {formError && <p className="scanner-form-error" role="alert" tabIndex={-1} ref={formErrorRef}>{formError}</p>}
          <div className="scanner-form-actions">
            <Button type="submit" disabled={submitting || analyzingImage || (!url.trim() && !text.trim() && !file)}>
              {submitting ? "Processing selected inputs..." : "Process selected inputs"}
            </Button>
          </div>
        </form>
      </Card>

      {rows.length > 0 && (
        <section className="scanner-multi-results" aria-labelledby="multi-results-title">
          <div className="scanner-results-heading">
            <div>
              <h2 id="multi-results-title">Individual results</h2>
              <p>Results remain separate; review each classification and its evidence.</p>
            </div>
          </div>
          <div className="scanner-multi-result-list">
            {rows.map((row) => (
              <article className="scanner-multi-result" key={row.key}>
                <div className="scanner-multi-result-heading">
                  <h3>{row.title}</h3>
                  <StatusBadge variant={badgeVariant(row.state)}>{stateLabel(row.state)}</StatusBadge>
                </div>
                {row.state === "running" && <p className="scanner-progress" role="status">Processing this input with its existing service...</p>}
                {row.error && <p className="scanner-field-error" role="alert">{row.error}</p>}
                {row.key === "image" && row.extraction && (
                  <Card className="scanner-extraction-card">
                    <div className="scanner-extraction-meta">
                      <span>Text extraction: {row.extraction.engine}</span>
                      {row.extraction.ocr_confidence !== null && <span>OCR confidence: {(row.extraction.ocr_confidence * 100).toFixed(0)}%</span>}
                      {row.extraction.language && <span>Language: {row.extraction.language}</span>}
                      <span>{row.extraction.text_chars.toLocaleString()} characters</span>
                    </div>
                    {row.extraction.warnings.map((warning) => (
                      <p className="scanner-inline-warning" key={warning}>{warning}</p>
                    ))}
                    {row.extraction.flags.length > 0 && (
                      <p className="scanner-inline-warning">File findings: {row.extraction.flags.join(", ")}</p>
                    )}
                    {row.extraction.qr_urls.length > 0 && (
                      <div className="scanner-qr-content">
                        <p>QR content (not opened)</p>
                        <ul>{row.extraction.qr_urls.map((qrUrl) => <li key={qrUrl}><code>{qrUrl}</code></li>)}</ul>
                      </div>
                    )}
                    <label className="scanner-field-label" htmlFor="multi-extracted-text">
                      Review and edit the extracted text before analysis
                    </label>
                    <textarea
                      id="multi-extracted-text"
                      className="input scanner-textarea scanner-extracted-text"
                      rows={7}
                      maxLength={20000}
                      value={imageText}
                      disabled={analyzingImage}
                      aria-invalid={imageText.length > 20000}
                      aria-describedby={`multi-extracted-help${imageText.length > 20000 ? " multi-extracted-error" : ""}`}
                      onChange={(event) => {
                        setImageText(event.target.value);
                        setImageError("");
                        updateRow("image", { state: "ready", analysis: undefined });
                      }}
                    />
                    <div className="scanner-field-meta">
                      <p className="scanner-field-help" id="multi-extracted-help">Only this reviewed text, extracted flags, and QR contents are sent for analysis.</p>
                      <span className="scanner-character-count">{imageText.length.toLocaleString()} / 20,000</span>
                    </div>
                    {imageText.length > 20000 && <p className="scanner-field-error" id="multi-extracted-error" role="alert">Shorten the extracted text to 20,000 characters or fewer.</p>}
                    {!imageText.trim() && row.extraction.qr_urls.length === 0 && (
                      <p className="scanner-inline-warning">No text or QR code content was extracted. There is nothing to analyze yet.</p>
                    )}
                    {imageError && <p className="scanner-field-error" role="alert">{imageError}</p>}
                    {row.state !== "complete" && (
                      <Button
                        onClick={() => void analyzeScreenshot()}
                        disabled={analyzingImage || imageText.length > 20000 || (!imageText.trim() && row.extraction?.qr_urls.length === 0)}
                      >
                        {analyzingImage ? "Analyzing screenshot..." : "Analyze reviewed screenshot"}
                      </Button>
                    )}
                  </Card>
                )}
                {row.analysis && (
                  <>
                    {row.analysis.saved === false ? (
                      <p className="scanner-save-notice">History saving is off, so this result was not stored. It will not appear in scan history.</p>
                    ) : (
                      <p className="scanner-report-link"><Link to={`/reports/${row.analysis.id}`}>Open the full evidence report</Link></p>
                    )}
                    <ResultCard r={row.analysis.result} />
                  </>
                )}
              </article>
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
