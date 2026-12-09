# CYBERQUENCE AI

Explainable, consequence-aware digital-safety platform: FastAPI + Next.js/React/TypeScript/Tailwind, SQLite (dev) / PostgreSQL (prod).

## Quick start (Windows PowerShell)
```powershell
# backend
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pip install -r requirements-multimodal.txt   # optional: OCR, speech, QR (large)
copy .env.example .env
python -m ml.train
pytest
uvicorn app.main:app --reload
# frontend (second terminal)
cd frontend
pnpm install
pnpm dev              # http://localhost:5173
```
Upgrading from an older zip: delete `backend\cyberquence.db` once (new columns/tables).
Docker / cloud: see `docs/DEPLOYMENT.md`. Security status: `docs/SECURITY.md`. API: `docs/API.md`. Diagrams: `docs/ARCHITECTURE.md`.

## Cloud deployment stack

The supported architecture is:

- Vercel: Next.js frontend (set the project root to `frontend`)
- Render: FastAPI backend and ML inference APIs
- Supabase: persistent application database
- Upstash Redis: caching and temporary/rate-limiting data where configured

Set `NEXT_PUBLIC_API_BASE_URL` in Vercel to the public Render API origin. Set `DATABASE_URL` on Render to the Supabase transaction-pool URL and `DIRECT_URL` to the session-pool URL for migrations. Set `CORS_ORIGINS` to the Vercel frontend origin. Secrets and service-role credentials belong only on the backend. Upstash Redis is not currently consumed by the application; adding its URL to an env file alone does not connect it. No deployment claim is made until the services are tested end-to-end.

## Where each module lives
| Module | Code |
|---|---|
| MultiScan AI | `backend/app/modules/multiscan/` (rules, URL, email, ML, extract/, fusion) |
| IdentityGraph | `backend/app/modules/identity/` |
| ThreatChain | `backend/app/modules/threatchain/` |
| Consequence AI | `backend/app/modules/consequence/` |
| Evidence Engine | `backend/app/modules/evidence/` |
| Safety Action Engine | `backend/app/modules/safety/` |
| Pipeline tying them together | `backend/app/pipeline.py` |
