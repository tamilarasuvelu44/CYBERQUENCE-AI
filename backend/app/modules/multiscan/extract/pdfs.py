"""PDF text extraction with pypdf (pure Python). The PDF is never rendered or executed.
Active-content markers are only *detected* (looked up by name), never run."""

import io
import logging

from .validation import UploadError

logger = logging.getLogger("cyberquence.extract")
MAX_PAGES = 30
MAX_CHARS = 20_000


def extract_pdf(data: bytes) -> dict:
    from pypdf import PdfReader
    from pypdf.errors import PdfReadError

    try:
        reader = PdfReader(io.BytesIO(data), strict=False)
        if reader.is_encrypted:
            raise UploadError(
                "This PDF is password-protected. Remove the password yourself and upload it again; "
                "this tool will not try to open encrypted files.",
                422,
            )
        n_pages = len(reader.pages)
    except UploadError:
        raise
    except (PdfReadError, Exception):
        raise UploadError("The PDF is corrupted or cannot be read.", 422)

    flags, warnings = [], []
    try:
        root = reader.trailer["/Root"]
        if "/OpenAction" in root:
            flags.append("pdf_open_action")
        if "/AA" in root:
            flags.append("pdf_open_action")
        names = root.get("/Names")
        if names:
            names = names.get_object()
            if "/JavaScript" in names:
                flags.append("pdf_javascript")
            if "/EmbeddedFiles" in names:
                flags.append("pdf_embedded_files")
    except Exception:
        warnings.append("Could not inspect the PDF structure for active content.")

    parts, total = [], 0
    for i, page in enumerate(reader.pages[:MAX_PAGES]):
        try:
            t = page.extract_text() or ""
        except Exception:
            warnings.append(f"Page {i + 1} could not be read.")
            continue
        parts.append(t)
        total += len(t)
        if total >= MAX_CHARS:
            break
    text = "\n".join(parts).strip()
    truncated = n_pages > MAX_PAGES or len(text) > MAX_CHARS
    if truncated:
        warnings.append(
            f"Only the first {MAX_PAGES} pages / {MAX_CHARS} characters were read."
        )
    if not text:
        warnings.append(
            "No selectable text found. This may be a scanned PDF; take a screenshot of the page and use the image scanner (OCR)."
        )
    return {
        "text": text[:MAX_CHARS],
        "page_count": n_pages,
        "flags": sorted(set(flags)),
        "warnings": warnings,
        "truncated": truncated,
    }
