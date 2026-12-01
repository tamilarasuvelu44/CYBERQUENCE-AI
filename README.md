# CYBERQUENCE AI (phases 1 to 7 combined)

Explainable, consequence-aware digital-safety platform: FastAPI + React/TypeScript/Tailwind, SQLite (dev) / PostgreSQL (prod).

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
npm install
npm run dev          # http://localhost:5173
```
Upgrading from an older zip: delete `backend\cyberquence.db` once (new columns/tables).
Docker / cloud: see `docs/DEPLOYMENT.md`. Security status: `docs/SECURITY.md`. API: `docs/API.md`. Diagrams: `docs/ARCHITECTURE.md`.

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
