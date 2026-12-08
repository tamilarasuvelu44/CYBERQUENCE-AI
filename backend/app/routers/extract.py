"""Step 1 of the multimodal flow: turn an uploaded file into REVIEWABLE text. Nothing is analysed or saved here,
and the uploaded bytes are discarded as soon as the request ends."""

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile

from ..deps import get_current_user
from ..limiter import limiter
from ..models import User
from ..modules.multiscan.extract import audio, documents, images, pdfs
from ..modules.multiscan.extract.validation import (
    LIMITS,
    MB,
    UploadError,
    validate_upload,
)
from ..schemas import ExtractOut

router = APIRouter(prefix="/api/extract", tags=["extraction"])


def _read(request: Request, file: UploadFile, family: str) -> bytes:
    declared = request.headers.get("content-length")
    if declared and declared.isdigit() and int(declared) > LIMITS[family] + MB:
        raise HTTPException(
            413, f"File too large. Maximum is {LIMITS[family] // MB} MB."
        )
    return file.file.read(
        LIMITS[family] + 1
    )  # read one byte past the limit so oversize is detectable


def _guard(fn):
    try:
        return fn()
    except UploadError as e:
        raise HTTPException(e.status, e.message)


@router.post("/image", response_model=ExtractOut)
@limiter.limit("10/minute")
def extract_image(
    request: Request,
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
):
    data = _read(request, file, "image")

    def run():
        validate_upload(data, "image")
        arr = images.decode_image(data)
        qr = images.read_qr(arr)
        text, conf, engine = images.run_ocr(arr)
        warnings = [] if text else ["No text was detected in the image."]
        return ExtractOut(
            source="image",
            text=text,
            text_chars=len(text),
            warnings=warnings,
            ocr_confidence=conf,
            qr_urls=qr,
            engine=engine,
        )

    return _guard(run)


@router.post("/pdf", response_model=ExtractOut)
@limiter.limit("10/minute")
def extract_pdf(
    request: Request,
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
):
    data = _read(request, file, "pdf")

    def run():
        validate_upload(data, "pdf")
        r = pdfs.extract_pdf(data)
        return ExtractOut(
            source="pdf",
            text=r["text"],
            text_chars=len(r["text"]),
            warnings=r["warnings"],
            flags=r["flags"],
            page_count=r["page_count"],
            truncated=r["truncated"],
            engine="pypdf",
        )

    return _guard(run)


@router.post("/audio", response_model=ExtractOut)
@limiter.limit("5/minute")
def extract_audio(
    request: Request,
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
):
    data = _read(request, file, "audio")

    def run():
        s = validate_upload(data, "audio")
        r = audio.transcribe(data, s.fmt)
        warnings = [] if r["text"] else ["No speech was detected."]
        return ExtractOut(
            source="audio",
            text=r["text"],
            text_chars=len(r["text"]),
            warnings=warnings,
            language=r["language"],
            engine=r["engine"],
        )

    return _guard(run)


@router.post("/document", response_model=ExtractOut)
@limiter.limit("10/minute")
def extract_document(
    request: Request,
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
):
    data = _read(request, file, "document")

    def run():
        s = validate_upload(data, "document")
        r = (
            documents.extract_docx(data)
            if s.fmt == "docx"
            else documents.extract_txt(data)
        )
        return ExtractOut(
            source="document",
            text=r["text"],
            text_chars=len(r["text"]),
            warnings=r["warnings"],
            flags=r["flags"],
            truncated=r["truncated"],
            engine="python-docx" if s.fmt == "docx" else "text",
        )

    return _guard(run)
