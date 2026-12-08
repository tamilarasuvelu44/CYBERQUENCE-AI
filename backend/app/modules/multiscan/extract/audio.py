"""Speech-to-text for user-provided recordings using faster-whisper (CPU, 'tiny' model by default).
The audio is written to a random temp file, transcribed, and deleted immediately."""

import logging
import os
import tempfile

from .validation import UploadError

logger = logging.getLogger("cyberquence.extract")
MODEL_SIZE = os.getenv(
    "WHISPER_MODEL", "tiny"
)  # tiny (~75 MB) / base / small: bigger = slower on CPU
MAX_SECONDS = 600
_model = None


def transcribe(data: bytes, suffix: str) -> dict:
    global _model
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        raise UploadError(
            "Speech-to-text engine not installed. Run: pip install -r requirements-multimodal.txt",
            503,
        )
    if _model is None:
        _model = WhisperModel(
            MODEL_SIZE, device="cpu", compute_type="int8"
        )  # downloads the model on first use
    fd, path = tempfile.mkstemp(
        suffix="." + suffix
    )  # random name; user's file name is never used
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        try:
            segments, info = _model.transcribe(path, vad_filter=True)
            if info.duration and info.duration > MAX_SECONDS:
                raise UploadError(
                    f"Recording is too long (limit {MAX_SECONDS // 60} minutes).", 413
                )
            text = " ".join(s.text.strip() for s in segments).strip()
        except UploadError:
            raise
        except Exception:
            logger.warning("Transcription failed", exc_info=True)
            raise UploadError("The audio could not be decoded. Try WAV or MP3.", 422)
        return {
            "text": text,
            "language": info.language,
            "language_probability": round(float(info.language_probability), 2),
            "duration": round(float(info.duration or 0), 1),
            "engine": f"faster-whisper ({MODEL_SIZE})",
        }
    finally:
        try:
            os.remove(path)
        except OSError:
            pass
