import { DragEvent, useRef, useState } from "react";

interface FileUploadFieldProps {
  id: string;
  label: string;
  helpText: string;
  accept: string;
  file: File | null;
  disabled?: boolean;
  error?: string;
  previewUrl?: string | null;
  onFileChange: (file: File | null) => void;
}

function formatSize(bytes: number) {
  if (bytes < 1024 * 1024) return `${Math.max(1, Math.round(bytes / 1024))} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export default function FileUploadField({
  id,
  label,
  helpText,
  accept,
  file,
  disabled = false,
  error,
  previewUrl,
  onFileChange,
}: FileUploadFieldProps) {
  const [dragging, setDragging] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);

  function chooseFile(next: File | null) {
    if (disabled) return;
    onFileChange(next);
    if (inputRef.current) inputRef.current.value = "";
  }

  function handleDrop(event: DragEvent<HTMLDivElement>) {
    event.preventDefault();
    setDragging(false);
    chooseFile(event.dataTransfer.files.item(0));
  }

  return (
    <div className="scanner-file-field">
      <label className="scanner-field-label" htmlFor={id}>{label}</label>
      <div
        className={`scanner-dropzone${dragging ? " scanner-dropzone--active" : ""}${disabled ? " scanner-dropzone--disabled" : ""}`}
        onDragEnter={(event) => {
          event.preventDefault();
          if (!disabled) setDragging(true);
        }}
        onDragOver={(event) => {
          event.preventDefault();
          if (!disabled) setDragging(true);
        }}
        onDragLeave={(event) => {
          const nextTarget = event.relatedTarget;
          if (!(nextTarget instanceof Node) || !event.currentTarget.contains(nextTarget)) setDragging(false);
        }}
        onDrop={handleDrop}
      >
        <p className="scanner-dropzone-title">Drop a file here or choose one below</p>
        <input
          ref={inputRef}
          id={id}
          className="scanner-file-input"
          type="file"
          accept={accept}
          disabled={disabled}
          aria-describedby={`${id}-help${error ? ` ${id}-error` : ""}`}
          onChange={(event) => chooseFile(event.currentTarget.files?.item(0) ?? null)}
        />
      </div>
      <p className="scanner-field-help" id={`${id}-help`}>{helpText}</p>
      {error && <p className="scanner-field-error" id={`${id}-error`} role="alert">{error}</p>}
      {file && (
        <div className="scanner-selected-file">
          <span className="scanner-selected-file-name">{file.name} - {formatSize(file.size)}</span>
          <button type="button" className="scanner-remove-file" disabled={disabled} onClick={() => chooseFile(null)}>
            Remove file
          </button>
        </div>
      )}
      {previewUrl && <img className="scanner-image-preview" src={previewUrl} alt="Preview of the selected screenshot" />}
    </div>
  );
}
