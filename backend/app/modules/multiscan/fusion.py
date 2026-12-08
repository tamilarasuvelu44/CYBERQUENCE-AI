"""Evidence fusion: turn extraction output (OCR text, QR contents, PDF flags, transcript) into one analysis."""

from . import ml
from .analyzer import analyze_text
from .indicators import Indicator

# Only these server-known flags are accepted from the client, so arbitrary indicators cannot be injected.
FILE_FLAGS = {
    "pdf_javascript": (
        "attachment",
        "PDF contains embedded JavaScript (not executed)",
        0.35,
        True,
    ),
    "pdf_open_action": (
        "attachment",
        "PDF defines an action that runs when it is opened (not executed)",
        0.25,
        False,
    ),
    "pdf_embedded_files": (
        "attachment",
        "PDF contains embedded files (not opened)",
        0.20,
        False,
    ),
    "docx_macros": (
        "attachment",
        "Document contains a macro project (not run)",
        0.35,
        True,
    ),
}
SOURCES = {
    "image": "Screenshot/image",
    "pdf": "PDF document",
    "audio": "Audio transcript",
    "document": "Document (DOCX/TXT)",
}


def fuse(
    source: str,
    text: str,
    flags: list[str],
    qr_urls: list[str],
    ocr_confidence: float | None,
    language: str | None = None,
    extra_indicators: list[Indicator] | None = None,
) -> dict:
    inds = list(extra_indicators or [])
    for f in dict.fromkeys(flags):
        if f in FILE_FLAGS:
            cat, desc, w, strong = FILE_FLAGS[f]
            inds.append(Indicator(f, cat, desc, w, SOURCES.get(source, source), strong))
    missing = []
    if source == "image":
        missing.append(
            "Text was read by OCR and may contain mistakes. The visual layout, logos and sender were not assessed."
        )
        if ocr_confidence is not None and ocr_confidence < 0.80:
            missing.append(
                f"OCR confidence was low ({ocr_confidence:.0%}); findings may be incomplete."
            )
    if source == "audio":
        missing.append(
            "Speech-to-text can mis-hear words, and the speaker's voice or identity was not analysed."
        )
        if language and language != "en":
            missing.append(
                f"Detected language is '{language}'; the rules and model are English-only, so results are unreliable."
            )
    if qr_urls:
        missing.append(
            "QR code contents were decoded but the destinations were not visited."
        )
    predictor = None
    if source == "image":
        if ml.has_screenshot_model():
            predictor = ml.predict_screenshot_proba
        else:
            missing.append(
                "The screenshot OCR model is not loaded; the general message model was used instead."
            )
    res = analyze_text(
        text,
        predictor,
        kind=source,
        extra_indicators=inds,
        extra_urls=qr_urls,
        extra_missing=missing,
    )
    res["source"] = {
        "type": SOURCES.get(source, source),
        "qr_urls": qr_urls,
        "ocr_confidence": ocr_confidence,
    }
    return res
