"""Secure file extraction and OCR-backed screenshot analysis endpoints."""

import re
import time
from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user
from ..limiter import limiter
from ..models import User
from ..pipeline import run_scan
from ..schemas import AnalysisOut, ExtractOut, OcrAnalysisOut
from ..modules.multiscan.extract import audio, documents, images, pdfs
from ..modules.multiscan.extract.validation import (
    LIMITS,
    MB,
    UploadError,
    validate_upload,
)

router = APIRouter(prefix="/api/extract", tags=["extraction"])
ocr_router = APIRouter(prefix="/api/ocr", tags=["OCR analysis"])


def _analysis_out(row, saved: bool) -> AnalysisOut:
    return AnalysisOut(saved=saved, id=row.id, kind=row.kind, label=row.label,
                       risk_score=row.risk_score, created_at=row.created_at,
                       result=row.result)


@router.post("/ocr/analyze", response_model=OcrAnalysisOut)
@ocr_router.post("/analyze", response_model=OcrAnalysisOut)
@limiter.limit("5/minute")
def analyze_ocr_image(
    request: Request,
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """OCR an image then pass its real text and QR contents to the standard scan pipeline."""
    started = time.perf_counter()
    data = _read(request, file, "image")

    def run():
        validate_upload(data, "image")
        arr = images.decode_image(data)
        qr = images.read_qr(arr)
        text, ocr_confidence, engine = images.run_ocr(arr)
        combined = text[:20_000]
        if not combined.strip() and not qr:
            return OcrAnalysisOut(
                success=True, ocr_status="no_text", ocr_engine=engine,
                extracted_text="", detected_urls=[], suspicious_keywords=[],
                threat_type="undetermined", risk_level="UNDETERMINED",
                risk_score=None, confidence="low",
                explanation="No readable text or QR content was found. This image was not classified as safe.",
                recommendations=["Try a clearer screenshot with larger, sharper text."],
                processing_time_seconds=round(time.perf_counter() - started, 3),
            )
        row, saved = run_scan(db, user, "image", combined, qr_urls=qr,
                              ocr_confidence=ocr_confidence)
        result = row.result or {}
        label = result.get("label", "unable_to_determine")
        score = result.get("risk_score")
        risk = ("CRITICAL" if score is not None and score >= .85 else
                "HIGH" if label == "high_risk" else
                "MEDIUM" if label == "suspicious" else
                "LOW" if label == "low_risk" else "UNDETERMINED")
        indicators = result.get("indicators", [])
        urls = list(dict.fromkeys(
            [item.get("url", "") for item in result.get("urls", []) if item.get("url")]
            + re.findall(r"(?:https?://|www\.)[^\s<>\"']+", combined, re.I) + qr
        ))[:8]
        keywords = list(dict.fromkeys(
            word for word in ("otp", "one-time", "password", "verify", "urgent", "suspended",
                              "payment", "transfer", "prize", "refund", "account", "click")
            if re.search(rf"\b{re.escape(word)}\b", combined, re.I)
        ))
        recommendations = [
            str(item.get("text", "")).strip() if isinstance(item, dict) else str(item).strip()
            for item in result.get("safety", {}).get("actions", [])
        ]
        recommendations = [item for item in recommendations if item]
        if not recommendations:
            recommendations = ["Verify the sender through a known official channel.",
                               "Do not open links or share passwords, OTPs, or payment details."]
        explanation = result.get("summary", "Analysis completed.")
        if indicators:
            explanation += " Observed evidence: " + "; ".join(
                str(i.get("description", i.get("evidence", ""))) for i in indicators[:4]
                if i.get("description") or i.get("evidence")
            )
        return OcrAnalysisOut(
            success=True, ocr_status="completed", ocr_engine=engine,
            extracted_text=combined, detected_urls=urls, suspicious_keywords=keywords,
            threat_type=", ".join(dict.fromkeys(
                str(item.get("category", "")) for item in indicators if item.get("category")
            )) or label.replace("_", " "),
            risk_level=risk, risk_score=score,
            confidence=result.get("confidence", "low"), explanation=explanation,
            recommendations=recommendations, processing_time_seconds=round(time.perf_counter() - started, 3),
            truncated=len(text) > 20_000, analysis=_analysis_out(row, saved),
        )

    return _guard(run)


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
