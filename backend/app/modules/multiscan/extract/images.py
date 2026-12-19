"""Image handling: safe decode, QR-code reading (OpenCV) and OCR (RapidOCR, CPU, pip-installable)."""

import io
import logging
from functools import lru_cache
from pathlib import Path

from .validation import UploadError

logger = logging.getLogger("cyberquence.extract")
MAX_PIXELS = 25_000_000  # guard against decompression bombs
OCR_MAX_SIDE = 1800  # downscale big screenshots: faster on a CPU laptop
_ocr = None
_ocr_issue: str | None = None
TESSDATA_DIR = Path(__file__).resolve().parents[4] / "models" / "tessdata"


def _set_ocr_failure(exc: Exception) -> None:
    global _ocr_issue
    detail = str(exc).lower()
    _ocr_issue = (
        "libgomp_missing" if "libgomp" in detail else
        "native_runtime_missing" if "dll load failed" in detail or "cannot open shared object" in detail else
        "runtime_import_failed"
    )
    logger.warning("RapidOCR is unavailable; using bundled TesserOCR fallback (%s)", _ocr_issue)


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
    """Return (text, mean confidence 0..1, engine), preferring RapidOCR with TesserOCR fallback."""
    global _ocr
    try:
        if _ocr is None:
            from rapidocr_onnxruntime import RapidOCR

            _ocr = RapidOCR()
    except Exception as exc:
        _set_ocr_failure(exc)
        _ocr = False
    try:
        candidates = _ocr_candidates(arr)
    except Exception as exc:
        logger.warning("OCR preprocessing unavailable; using original image (%s)", type(exc).__name__)
        candidates = [arr]
    if _ocr:
        try:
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
                score = (sum(confidences) / len(confidences) * 100 if confidences else 0.0) + min(len(text), 800) / 100
                if score > best_score:
                    best_text, best_confidence, best_score = text, confidence, score
            if best_text:
                return best_text, best_confidence, "rapidocr"
        except Exception as exc:
            logger.warning("RapidOCR inference failed; using TesserOCR fallback (%s)", type(exc).__name__)
            _set_ocr_failure(exc)
            _ocr = False
    return _run_tesserocr(arr, candidates)


def _run_tesserocr(arr, candidates) -> tuple[str, float | None, str]:
    """CPU OCR fallback with bundled English trained data, independent of ONNX/MSVC."""
    if not _tesserocr_available():
        raise UploadError(
            "OCR engine is unavailable. Reinstall backend/requirements-ocr.txt and verify the bundled English OCR data.",
            503,
        )
    try:
        import cv2
        from PIL import Image
        from tesserocr import PSM, PyTessBaseAPI

        best_text = ""
        best_confidence = None
        best_score = -1.0
        with PyTessBaseAPI(path=str(TESSDATA_DIR), lang="eng", psm=PSM.AUTO) as api:
            for index, candidate in enumerate(candidates):
                rgb = arr if index == 0 else cv2.cvtColor(candidate, cv2.COLOR_BGR2RGB)
                api.SetImage(Image.fromarray(rgb))
                text = api.GetUTF8Text().strip()
                confidences = api.AllWordConfidences()
                confidence = (sum(confidences) / len(confidences) / 100) if confidences else None
                score = (sum(confidences) / len(confidences) if confidences else 0.0) + min(len(text), 800) / 800
                if text and score > best_score:
                    best_text, best_confidence, best_score = text, confidence, score
        return best_text, best_confidence, "tesserocr"
    except Exception as exc:
        logger.exception("TesserOCR failed while processing an image (%s)", type(exc).__name__)
        raise UploadError(
            "Screenshot OCR failed while reading this image. The service recorded the runtime error; please retry with a clearer screenshot.",
            503,
        ) from exc


@lru_cache(maxsize=1)
def _rapidocr_available() -> bool:
    try:
        import onnxruntime  # noqa: F401
        from rapidocr_onnxruntime import RapidOCR  # noqa: F401
        return True
    except (ImportError, OSError) as exc:
        _set_ocr_failure(exc)
        return False


@lru_cache(maxsize=1)
def _tesserocr_available() -> bool:
    try:
        from tesserocr import PyTessBaseAPI  # noqa: F401
        return (TESSDATA_DIR / "eng.traineddata").is_file()
    except (ImportError, OSError):
        return False


@lru_cache(maxsize=1)
def ocr_available() -> bool:
    return _rapidocr_available() or _tesserocr_available()


def ocr_status() -> dict[str, str | bool]:
    rapidocr = _rapidocr_available()
    tesserocr = _tesserocr_available()
    available = rapidocr or tesserocr
    return {
        "available": available,
        "engine": "rapidocr-onnxruntime" if rapidocr else "tesserocr" if tesserocr else "unavailable",
        "reason": "ready" if rapidocr else "rapidocr_unavailable_using_tesserocr" if tesserocr else (_ocr_issue or "no_ocr_backend"),
    }
