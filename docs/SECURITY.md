# Security status (Phase 7): what is implemented, what is not

## Implemented (needs your test run to confirm)
| Control | Where |
|---|---|
| Password hashing (bcrypt), strong-password rule, constant-time-ish login | `security.py`, `schemas.py`, `routers/auth.py` |
| HttpOnly + SameSite=Lax session cookie, `Secure` in production | `routers/auth.py` |
| CSRF defence: HMAC token bound to the session, required for cookie-authenticated writes | `deps.py` |
| Account lockout (5 failures → 15 min) and per-IP rate limits | `routers/auth.py`, `limiter.py` |
| Role-based access (user/admin), admin only by CLI, admin sees counts not content | `deps.py`, `routers/admin.py`, `manage.py` |
| Per-user data scoping on every history query (404 for other users' ids) | `routers/analyze.py` |
| Security headers: CSP, nosniff, frame deny, no-store on API, HSTS in production | `main.py` |
| Trusted-host check, request-size limit, docs/OpenAPI disabled in production | `main.py` |
| Refuses to start in production with the dev key, short key or SQLite | `config.py` |
| Audit trail without content; IPs stored only as keyed hashes; kept 365 days | `audit.py`, `models.py` |
| Retention limits per user (7/30/90/365 days), "don't save history" option, automatic purge | `maintenance.py`, `routers/privacy.py` |
| Data export and password-confirmed account deletion | `routers/privacy.py` |
| SQL injection: all queries via SQLAlchemy parameters | everywhere |
| XSS: React escapes output; no `dangerouslySetInnerHTML`; strict CSP | frontend, `main.py` |
| Upload validation (magic bytes, size, bomb guard), no execution, no storage | Phase 3 modules |
| Container: non-root, read-only filesystem, all capabilities dropped | `Dockerfile`, `docker-compose.yml` |
| Secrets only from environment variables; `.env` ignored by git and Docker | `.gitignore`, `.dockerignore` |

| ThreatChain/IdentityGraph only ever read the signed-in user's own rows | `pipeline.py`, `routers/identity.py`, `routers/threatchain.py` |
| DOCX zip-bomb, encryption and macro checks; documents never executed | `extract/documents.py` |
| Reports escape all HTML; exports sent with a restrictive CSP | `modules/evidence/report.py`, `routers/reports.py` |

## NOT implemented (do not claim in your report)
- Phase 4 to 6 features have only been tested through unit tests of the pure modules; the API/React layers need your first run.
- No malware-scanning integration (only an extension point is documented); no isolated worker for risky files.
- Notification preferences: there is no notification system, so no such setting exists.
- "Potential organisational impact" is not assessed (single-user tool).
- OCR prefers RapidOCR and falls back to TesserOCR with bundled English data if ONNX Runtime cannot load. Screenshot text is processed locally by the backend and passed to the existing analysis pipeline.
- No frontend tests and no end-to-end browser tests have been written.
- No penetration test or third-party audit has been done. No automated dependency/vulnerability scan has been run.
- Extraction (OCR/PDF/audio) runs inside the API container, not in a separate sandbox.
- Request-size limit relies on the Content-Length header; a reverse proxy limit (e.g. 30 MB) should back it up.
- No email verification, no password reset, no MFA.
- Rate limits and lockout counters are per-instance (lockout is in the database, rate limits are in memory).
- No encryption of the database at rest beyond what the hosting provider gives you.
- No external threat-intelligence feeds, so there is no "threat-indicator sharing" and no consent toggle for it.
- Cloud-based AI inference and model/rule update channels are not built; the models run inside the app.
- Error monitoring (e.g. Sentry) is not connected; only structured logs exist.
