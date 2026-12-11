import asyncio
import logging
import time
import uuid
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from .config import settings
from .database import Base, SessionLocal, engine
from .integrations import integration_status, upstash
from .limiter import limiter
from .logging_config import setup_logging
from .maintenance import purge_loop
from .routers import (
    account,
    admin,
    analyze,
    assistant,
    auth,
    dashboard,
    extract,
    identity,
    privacy,
    reports,
    threatchain,
)

logger = logging.getLogger("cyberquence.email_parser")

setup_logging(settings.log_level)
settings.check_production_ready()
log = logging.getLogger("cyberquence.http")

API_CSP = "default-src 'none'; frame-ancestors 'none'"
APP_CSP = (
    "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
    "connect-src 'self'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'"
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    if settings.create_tables:
        Base.metadata.create_all(
            bind=engine
        )  # development convenience; production uses `alembic upgrade head`
    task = asyncio.create_task(purge_loop())
    yield
    task.cancel()


app = FastAPI(
    title="CYBERQUENCE AI",
    version="0.8.0",
    lifespan=lifespan,
    docs_url=None if settings.is_prod else "/docs",
    redoc_url=None,
    openapi_url=None if settings.is_prod else "/openapi.json",
)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

if settings.is_prod:
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=settings.host_list)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Authorization", "Content-Type", "X-CSRF-Token"],
)


@app.middleware("http")
async def request_pipeline(request: Request, call_next):
    """Request id + size limit + security headers + structured access log (no bodies, no query strings)."""
    rid, start = uuid.uuid4().hex[:12], time.perf_counter()
    declared = request.headers.get("content-length")
    if (
        declared
        and declared.isdigit()
        and int(declared) > settings.max_body_mb * 1024 * 1024
    ):
        response = JSONResponse({"detail": "Request too large"}, status_code=413)
    else:
        throttled = False
        if upstash.configured and request.method == "POST":
            forwarded = request.headers.get("x-forwarded-for", "")
            ip = (
                forwarded.split(",", 1)[0].strip()
                if forwarded
                else (request.client.host if request.client else "unknown")
            )
            minute = int(time.time()) // 60
            if request.url.path.startswith("/api/analyze/"):
                key = f"cyberquence:rate:analyze:{ip}:{minute}"
                allowed = upstash.fixed_window(key, 30, 60)
            elif request.url.path.startswith("/api/extract/"):
                key = f"cyberquence:rate:extract:{ip}:{minute}"
                allowed = upstash.fixed_window(key, 10, 60)
            else:
                allowed = True
            if not allowed:
                response = JSONResponse(
                    {"detail": "Too many requests"},
                    status_code=429,
                )
                throttled = True
        if not throttled:
            try:
                response = await call_next(request)
            except Exception:
                log.exception(
                    "unhandled error",
                    extra={
                        "request_id": rid,
                        "method": request.method,
                        "path": request.url.path,
                    },
                )
                response = JSONResponse(
                    {"detail": "Internal server error", "request_id": rid}, status_code=500
                )
    is_api = request.url.path.startswith("/api")
    is_docs = request.url.path in ("/docs", "/openapi.json")
    response.headers["X-Request-ID"] = rid
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    if not is_docs:
        response.headers["Content-Security-Policy"] = API_CSP if is_api else APP_CSP
    if is_api:
        response.headers["Cache-Control"] = "no-store"
    if settings.secure_cookies:
        response.headers["Strict-Transport-Security"] = (
            "max-age=31536000; includeSubDomains"
        )
    log.info(
        "request",
        extra={
            "request_id": rid,
            "method": request.method,
            "path": request.url.path,
            "status": response.status_code,
            "ms": round((time.perf_counter() - start) * 1000, 1),
        },
    )
    return response


@app.get("/api/health")
def health():
    from .modules.multiscan import ml
    from .modules.multiscan.extract.images import ocr_available
    model_status = ml.status()

    return {
        "status": "ok",
        "phase": 7,
        "includes": "phases 1-7",
        "integrations": integration_status(),
        "ocr": {"available": ocr_available(), "engine": "rapidocr-onnxruntime"},
        "models": {
            "message": bool(model_status.get("message", {}).get("loaded")),
            "url": bool(model_status.get("url", {}).get("loaded")),
            "urlbert": bool(model_status.get("urlbert", {}).get("loaded")),
            "screenshot": bool(model_status.get("screenshot", {}).get("loaded")),
            "version": model_status.get("model_version", "none"),
        },
    }


@app.get("/api/health/ready")
def ready():
    """Readiness probe: can we reach the database?"""
    try:
        with SessionLocal() as db:
            db.execute(text("SELECT 1"))
        return {"status": "ready"}
    except SQLAlchemyError:
        log.exception("Database readiness check failed")
        return JSONResponse(
            {"status": "database unavailable"},
            status_code=503,
        )

for r in (
    auth,
    analyze,
    assistant,
    extract,
    privacy,
    admin,
    identity,
    threatchain,
    reports,
    dashboard,
    account,
):
    app.include_router(r.router)
app.include_router(extract.ocr_router)

# Serve the built React app from the same origin (Docker/cloud). Registered last so /api/* always wins.
_dist = Path(settings.frontend_dist) if settings.frontend_dist else None
if _dist and _dist.is_dir():
    app.mount("/assets", StaticFiles(directory=_dist / "assets"), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    def spa(full_path: str):
        if full_path.startswith("api/"):
            raise HTTPException(404, "Not found")
        target = (_dist / full_path).resolve()
        if (
            full_path and target.is_file() and _dist.resolve() in target.parents
        ):  # blocks ../ traversal
            return FileResponse(target)
        return FileResponse(_dist / "index.html")
