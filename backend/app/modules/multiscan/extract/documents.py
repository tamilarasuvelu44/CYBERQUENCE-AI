"""DOCX and TXT extraction. A DOCX is a ZIP file, so it is checked for zip bombs before it is opened,
and nothing inside it (macros, embedded objects, links) is ever run or followed."""

import io
import zipfile

from .validation import UploadError

MAX_CHARS = 20_000
MAX_UNCOMPRESSED = 50 * 1024 * 1024
MAX_ENTRIES = 2000


def extract_docx(data: bytes) -> dict:
    try:
        zf = zipfile.ZipFile(io.BytesIO(data))
        infos = zf.infolist()
    except zipfile.BadZipFile:
        raise UploadError("The document is corrupted or is not a valid DOCX file.", 422)
    if len(infos) > MAX_ENTRIES or sum(i.file_size for i in infos) > MAX_UNCOMPRESSED:
        raise UploadError(
            "The document is unusually large when unpacked and was refused for safety.",
            413,
        )
    names = set(zf.namelist())
    if "word/document.xml" not in names:
        raise UploadError("This ZIP file is not a Word document.", 415)
    if any(i.flag_bits & 0x1 for i in infos):
        raise UploadError(
            "This document is password-protected. This tool will not open encrypted files.",
            422,
        )
    flags = (
        ["docx_macros"]
        if any(n.lower().endswith("vbaproject.bin") for n in names)
        else []
    )
    try:
        from docx import Document

        doc = Document(io.BytesIO(data))
        parts = [p.text for p in doc.paragraphs if p.text.strip()]
        for t in doc.tables:
            for row in t.rows:
                parts.append(
                    " | ".join(c.text.strip() for c in row.cells if c.text.strip())
                )
    except ImportError:
        raise UploadError(
            "DOCX support is not installed. Run: pip install -r requirements.txt", 503
        )
    except Exception:
        raise UploadError("The DOCX file could not be read.", 422)
    text = "\n".join(parts).strip()
    warnings = []
    if len(text) > MAX_CHARS:
        warnings.append(f"Only the first {MAX_CHARS} characters were read.")
    if not text:
        warnings.append(
            "No text was found in the document (it may contain only images; use the screenshot scanner)."
        )
    return {
        "text": text[:MAX_CHARS],
        "flags": flags,
        "warnings": warnings,
        "truncated": len(text) > MAX_CHARS,
    }


def extract_txt(data: bytes) -> dict:
    if b"\x00" in data[:4096]:
        raise UploadError("This does not look like a plain-text file.", 415)
    text = data.decode("utf-8", errors="replace").strip()
    warnings = (
        ["Some characters could not be decoded and were replaced."]
        if "\ufffd" in text
        else []
    )
    if len(text) > MAX_CHARS:
        warnings.append(f"Only the first {MAX_CHARS} characters were read.")
    return {
        "text": text[:MAX_CHARS],
        "flags": [],
        "warnings": warnings,
        "truncated": len(text) > MAX_CHARS,
    }
