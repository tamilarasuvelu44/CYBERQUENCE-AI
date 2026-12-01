# API reference (all paths start with `/api`; interactive docs at `/docs` in development only)

Authentication: browser sessions use an HttpOnly cookie plus an `X-CSRF-Token` header (the web app does this for you). API tools may send `Authorization: Bearer <token>` instead. Errors are `{"detail": "..."}` with 401 (not signed in), 403 (forbidden / CSRF), 404 (not found or not yours), 413 (too large), 415 (unsupported type), 422 (validation), 429 (rate limit / lockout).

| Method & path | Purpose | Body / query |
|---|---|---|
| POST `/auth/register` | Create account (needs `accept_terms`) | `email, full_name, password (10+ chars, letters+digits), accept_terms` |
| POST `/auth/login` | Sign in, sets cookies | `email, password` |
| POST `/auth/logout` | Clear cookies | |
| GET `/auth/me` | Current user | |
| PUT `/account/profile` | Change name | `full_name` |
| POST `/account/password` | Change password | `current_password, new_password` |
| POST `/analyze/text` | Scan a message or transcript | `{"text": "..."}` (max 10 000 chars) |
| POST `/analyze/url` | Scan a URL (offline, never opened) | `{"url": "..."}` |
| POST `/analyze/email` | Scan a pasted email with headers | `{"raw": "..."}` |
| POST `/extract/image` `/pdf` `/document` `/audio` | Step 1: upload, get reviewable text (nothing saved) | multipart `file` |
| POST `/analyze/multimodal` | Step 2: analyse reviewed text | `source (image/pdf/document/audio), text, flags, qr_urls, ocr_confidence, language` |
| GET `/history` | Your saved scans | `label, kind, q, since, until, limit, offset` |
| GET `/history/{id}` / DELETE | One saved scan / delete it | |
| GET `/reports/{id}` | Evidence report (facts, claims, inferences, assumptions, consequences, actions, chain) | |
| GET `/reports/{id}/export` | Download report | `format=md` or `html` |
| GET `/identity/graph` | Your IdentityGraph | |
| GET/POST/DELETE `/identity/trusted` | Contacts you recorded as official | `org, kind (domain/phone/email/upi), value, note` |
| GET `/threatchain` | Your chains (computed live) | |
| GET `/threatchain/{id}` | Investigation: links, timeline, graph, consequences, actions | |
| POST `/threatchain/dismiss` | Say two scans are NOT related | `event_a, event_b` |
| GET `/threatchain/dismissed/list`, DELETE `/threatchain/dismissed/{id}` | Review or restore dismissals | |
| GET `/dashboard` | Your counts and 14-day series | |
| GET/PUT `/privacy` | Retention days (7/30/90/365) and history saving | |
| GET `/privacy/export` | Download all your data (JSON) | |
| POST `/privacy/delete-account` | Permanent deletion | `password, confirm: "DELETE"` |
| GET `/admin/stats`, `/admin/audit`, `/admin/system` | Admin only: counts, audit trail, engine status, evaluation | |
| GET `/health`, `/health/ready` | Liveness and readiness | |

Example:
```powershell
curl.exe -X POST http://127.0.0.1:8000/api/analyze/text -H "Authorization: Bearer <token>" -H "Content-Type: application/json" -d "{\"text\": \"Pay Rs 500 registration fee to confirm your job\"}"
```
Result fields: `label` (high_risk / suspicious / low_risk / unable_to_determine), `risk_score` (heuristic 0 to 1, NOT a fraud probability), `confidence` (qualitative), `indicators[]` (each with evidence), `identity`, `consequence`, `safety`, `missing_evidence`, `limitations`.

Not versioned: endpoints live at `/api/...` (no `/v1`). Changing them would need a new prefix.
