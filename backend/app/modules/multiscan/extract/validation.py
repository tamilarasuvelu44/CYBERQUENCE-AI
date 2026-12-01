"""Safe-upload checks. We never trust the file name, extension or browser-supplied MIME type:
the file's own first bytes (magic numbers) decide what it is."""
from dataclasses import dataclass

MB = 1024 * 1024
LIMITS = {"image": 8 * MB, "pdf": 10 * MB, "audio": 25 * MB}


class UploadError(Exception):
    """Raised with a user-safe message and an HTTP status code."""

    def __init__(self, message: str, status: int = 400):
        super().__init__(message)
        self.message, self.status = message, status


@dataclass(frozen=True)
class Sniffed:
    family: str   # image | pdf | audio
    fmt: str      # png, jpeg, webp, pdf, wav, mp3, m4a, ogg, flac


def sniff(data: bytes) -> Sniffed | None:
    h = data[:16]
    if h.startswith(b"\x89PNG\r\n\x1a\n"):
        return Sniffed("image", "png")
    if h.startswith(b"\xff\xd8\xff"):
        return Sniffed("image", "jpeg")
    if h[:4] == b"RIFF" and h[8:12] == b"WEBP":
        return Sniffed("image", "webp")
    if data[:1024].lstrip().startswith(b"%PDF-"):
        return Sniffed("pdf", "pdf")
    if h[:4] == b"RIFF" and h[8:12] == b"WAVE":
        return Sniffed("audio", "wav")
    if h[:3] == b"ID3" or (h[:2] in (b"\xff\xfb", b"\xff\xf3", b"\xff\xf2")):
        return Sniffed("audio", "mp3")
    if h[4:8] == b"ftyp":
        return Sniffed("audio", "m4a")
    if h[:4] == b"OggS":
        return Sniffed("audio", "ogg")
    if h[:4] == b"fLaC":
        return Sniffed("audio", "flac")
    return None


def validate_upload(data: bytes, expected_family: str) -> Sniffed:
    if not data:
        raise UploadError("The file is empty.")
    limit = LIMITS[expected_family]
    if len(data) > limit:
        raise UploadError(f"File too large. Maximum for this type is {limit // MB} MB.", 413)
    s = sniff(data)
    if s is None or s.family != expected_family:
        raise UploadError(f"Unsupported or mismatched file. Expected a {expected_family} file "
                          f"(images: PNG/JPEG/WebP, documents: PDF, audio: WAV/MP3/M4A/OGG/FLAC).", 415)
    return s
