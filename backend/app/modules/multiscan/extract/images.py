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
    result, _ = _ocr(arr)
    if not result:
        return "", None, "rapidocr"
    lines = [r[1] for r in result]
    confs = [float(r[2]) for r in result]
    return "\n".join(lines), sum(confs) / len(confs), "rapidocr"
