# CYBERQUENCE AI: deployment, migrations, backup (Phase 7)

Provider limits below were checked on 2026-11-30 from the providers' own documentation. They change; re-check before relying on them.

## 1. Local production-like run (recommended for the college demo)
```powershell
copy .env.production.example .env
python -c "import secrets; print(secrets.token_urlsafe(48))"      # paste as SECRET_KEY in .env
# choose any POSTGRES_PASSWORD in .env
docker compose up --build
```
Open http://localhost:8000 . Docker Desktop on 8 GB RAM is fine for this (Postgres + one Python container). The Docker image always installs the CPU RapidOCR engine for screenshots; `INSTALL_MULTIMODAL=true` additionally installs the larger speech transcription dependencies.

For a native Windows backend, run `pip install -r requirements-ocr.txt` in the active backend virtual environment and install the [Microsoft Visual C++ 2015–2022 x64 runtime](https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist?view=msvc-170), which ONNX Runtime requires. Then restart FastAPI. Confirm `/api/health` reports `ocr.available: true`.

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

## 3. Supported cloud architecture

The project uses its existing providers:

```mermaid
flowchart LR
  V[Vercel frontend] --> R[Render FastAPI backend]
  R --> M[Existing ML detection modules]
  R --> S[(Supabase PostgreSQL)]
  R -. where configured .-> U[(Upstash Redis)]
```

Vercel serves the Next.js frontend from the `frontend` directory. Render hosts the FastAPI application and ML inference APIs. Supabase is the persistent database. Upstash Redis is not currently consumed by the application.

Render steps:
1. Push the repository to GitHub.
2. Create a Supabase PostgreSQL database. Set `DATABASE_URL` to the transaction pooler URL (port 6543) and `DIRECT_URL` to the session pooler URL (port 5432) for migrations.
3. Create a Render Docker web service from the repository root.
4. Set `ENVIRONMENT=production`, `SECRET_KEY`, `DATABASE_URL`, `DIRECT_URL`, `ALLOWED_HOSTS`, and `CORS_ORIGINS`.
5. Configure the Vercel project root as `frontend` so Vercel detects the Next.js application.
6. Set `NEXT_PUBLIC_API_BASE_URL` in Vercel to the public Render origin. Next.js exposes this URL to the browser during build; it must not contain credentials.
7. Configure the Vercel frontend origin as the Render CORS origin.

Keep database, Redis and application secrets on Render only. Never expose service-role keys or Redis credentials in Vercel environment variables that are prefixed for browser use. Setting `REDIS_URL` alone does not enable Redis-backed rate limiting or caching; the current rate limiter remains per-process in memory.

### Prisma in the Next.js frontend

The frontend has a Prisma 7 client scaffold for future server-side Next.js data access. The existing FastAPI backend continues to use SQLAlchemy; no models have been introspected or migrated for Prisma yet.

1. Copy `frontend/.env.example` to `frontend/.env.local` and replace `[YOUR-PASSWORD]` with the Supabase database password. URL-encode special characters.
2. Set `DATABASE_URL` to the transaction pooler URL and `DIRECT_URL` to the session pooler URL. In Vercel, add both as server-only environment variables; never prefix them with `NEXT_PUBLIC_`.
3. From `frontend`, run `pnpm prisma:db-pull` to introspect the existing database before adding Prisma models or migrations.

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
