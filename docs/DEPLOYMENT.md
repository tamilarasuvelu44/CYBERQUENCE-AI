# CYBERQUENCE AI: deployment, migrations, backup (Phase 7)

Provider limits below were checked on 2026-11-30 from the providers' own documentation. They change; re-check before relying on them.

## 1. Local production-like run (recommended for the college demo)
```powershell
copy .env.production.example .env
python -c "import secrets; print(secrets.token_urlsafe(48))"      # paste as SECRET_KEY in .env
# choose any POSTGRES_PASSWORD in .env
docker compose up --build
```
Open http://localhost:8000 . Docker Desktop on 8 GB RAM is fine for this (Postgres + one Python container); keep `INSTALL_MULTIMODAL=false` unless you need OCR/speech inside Docker (adds roughly 1 GB).

Make yourself admin (after registering in the browser):
```powershell
docker compose exec app python -m app.manage promote you@example.com
```

## 2. Database migrations
- Development (SQLite) creates tables automatically. **If you used Phase 1 to 3, delete `backend/cyberquence.db` once**: Phase 7 added columns that auto-create will not add to an old file.
- Production runs `alembic upgrade head` on every container start (see Dockerfile).
- Migrations in order: 0001 initial, 0002 identity/threatchain tables, 0003 dismissed links.
- After you change `app/models.py`: `cd backend; alembic revision --autogenerate -m "describe change"`, review the generated file, commit it.
- Existing dev database you want to keep: `alembic stamp 0001` only if its tables already match; otherwise start fresh.

## 3. Cloud options
| Option | Good for | Watch out for |
|---|---|---|
| Docker Compose on your laptop | Live demo, no cost, no network risk | Not reachable by others |
| Render (Docker web service + Render Postgres) | Quick public demo | Free web services spin down after 15 min idle; free Postgres expires after 30 days, is 1 GB and has no backups; free services have no persistent disk |
| Google Cloud Run | Scale-to-zero container with an always-free monthly quota | A billing account is required; the free quota covers compute and requests, not a database, so check what a managed Postgres would cost |

Render steps (demo): push the repo to GitHub; New → Postgres (free); New → Web Service → "Docker" → root `Dockerfile`; set environment variables `ENVIRONMENT=production`, `SECRET_KEY`, `DATABASE_URL` (link the database; `postgres://` is accepted and converted), `ALLOWED_HOSTS=<your-service>.onrender.com`. HTTPS is provided by the platform, so leave `COOKIE_SECURE` unset (secure by default in production).
Because a free Postgres expires, **export your demo data (`scripts/backup.sh`) before day 30**, or use the laptop deployment for the final viva.

## 4. Backup and recovery
- Backup: `.\scripts\backup.ps1` creates `backups\cyberquence-<time>.dump` (PostgreSQL custom format).
- Restore: `.\scripts\restore.ps1 backups\cyberquence-<time>.dump` (asks you to type RESTORE).
- Test a restore at least once into a throwaway database before you depend on it.
- Users can export their own data (Privacy page) and delete their account.

## 5. Operations
- Liveness: `GET /api/health`. Readiness (checks the database): `GET /api/health/ready`.
- Logs are JSON lines on stdout with a request id; no bodies, query strings or tokens.
- Admin page shows counts, audit trail and engine status (no user content).
- Retention purge runs every 6 hours inside the app (`python -m app.maintenance` to run it once).
- Rate limits are per process in memory. With more than one instance you need a shared store such as Redis (not implemented).
