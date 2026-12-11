"""Image handling: safe decode, QR-code reading (OpenCV) and OCR (RapidOCR, CPU, pip-installable)."""

import io
import logging

from .validation import UploadError

logger = logging.getLogger("cyberquence.extract")
MAX_PIXELS = 25_000_000  # guard against decompression bombs
OCR_MAX_SIDE = 1800  # downscale big screenshots: faster on a CPU laptop
_ocr = None


def decode_image(data: bytes):
    """Return an RGB numpy array. Raises UploadError for corrupt or oversized images."""
    try:
        from PIL import Image

        Image.MAX_IMAGE_PIXELS = MAX_PIXELS
        img = Image.open(io.BytesIO(data))
        img.verify()  # structural check
        img = Image.open(
            io.BytesIO(data)
        )  # verify() invalidates the object; reopen to load
        if img.width * img.height > MAX_PIXELS:
            raise UploadError("Image resolution is too large.", 413)
        img = img.convert("RGB")
        if max(img.size) > OCR_MAX_SIDE:
            img.thumbnail((OCR_MAX_SIDE, OCR_MAX_SIDE))
        import numpy as np

        return np.array(img)
    except UploadError:
        raise
    except Exception:
        raise UploadError("The image is corrupted or cannot be read.", 422)


def read_qr(arr) -> list[str]:
    """Decode QR codes (a common 'quishing' vector). Returns decoded strings; never opens them."""
    try:
        import cv2

        det = cv2.QRCodeDetector()
        ok, decoded, _pts, _ = det.detectAndDecodeMulti(
            cv2.cvtColor(arr, cv2.COLOR_RGB2BGR)
        )
        if ok:
            return [d for d in decoded if d][:5]
    except Exception:
        logger.warning("QR detection failed", exc_info=True)
    return []


def _ocr_candidates(arr):
    """Keep the original and add conservative contrast/sharpen variants for small text."""
    import cv2
    import numpy as np

    bgr = cv2.cvtColor(arr, cv2.COLOR_RGB2BGR)
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(gray)
    denoised = cv2.fastNlMeansDenoising(clahe, None, h=5, templateWindowSize=7, searchWindowSize=21)
    sharpened = cv2.addWeighted(denoised, 1.5, cv2.GaussianBlur(denoised, (0, 0), 2), -0.5, 0)
    thresholded = cv2.adaptiveThreshold(
        sharpened, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 31, 9
    )
    # RapidOCR accepts color or grayscale arrays; retain the original first so that
    # preprocessing is only a supporting signal, never a replacement for source pixels.
    return [
        bgr,
        cv2.cvtColor(sharpened, cv2.COLOR_GRAY2BGR),
        cv2.cvtColor(thresholded, cv2.COLOR_GRAY2BGR),
    ]


def run_ocr(arr) -> tuple[str, float | None, str]:
    """Return (text, mean confidence 0..1, engine). Raises UploadError(503) if the engine is not installed."""
    global _ocr
    try:
        if _ocr is None:
            from rapidocr_onnxruntime import RapidOCR

            _ocr = RapidOCR()
    except ImportError:
        raise UploadError(
            "OCR engine not installed. Install requirements-ocr.txt; it is included in the production Docker image.",
            503,
        )
    candidates = _ocr_candidates(arr)
    best_text = ""
    best_confidence = None
    best_score = -1.0
    for candidate in candidates:
        result, _ = _ocr(candidate)
        if not result:
            continue
        text = "\n".join(str(line[1]).strip() for line in result if len(line) > 1 and str(line[1]).strip())
        confidences = [float(line[2]) for line in result if len(line) > 2]
        confidence = sum(confidences) / len(confidences) if confidences else None
        score = (sum(confidences) if confidences else 0.0) + min(len(text), 400) / 1000
        if score > best_score:
            best_text, best_confidence, best_score = text, confidence, score
    if not best_text:
        return "", None, "rapidocr"
    return best_text, best_confidence, "rapidocr"


def ocr_available() -> bool:
    import importlib.util
    return importlib.util.find_spec("rapidocr_onnxruntime") is not None
