"""Structured JSON logs. We log WHAT happened (method, path, status, timing), never request bodies,
query strings, uploaded content, passwords or tokens."""

import json
import logging
from datetime import UTC, datetime


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        data = {
            "ts": datetime.now(UTC).isoformat(timespec="milliseconds"),
            "level": record.levelname,
            "logger": record.name,
            "msg": record.getMessage(),
        }
        for k in ("request_id", "method", "path", "status", "ms"):
            if hasattr(record, k):
                data[k] = getattr(record, k)
        if record.exc_info:
            data["exc_type"] = (
                record.exc_info[0].__name__ if record.exc_info[0] else None
            )  # type only, no traceback text with data
        return json.dumps(data, ensure_ascii=False)


def setup_logging(level: str = "INFO") -> None:
    h = logging.StreamHandler()
    h.setFormatter(JsonFormatter())
    root = logging.getLogger()
    root.handlers = [h]
    root.setLevel(level.upper())
    logging.getLogger(
        "uvicorn.access"
    ).disabled = True  # we log requests ourselves, without query strings
