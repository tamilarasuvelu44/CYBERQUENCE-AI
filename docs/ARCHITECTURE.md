# Architecture (Mermaid diagrams render on GitHub and in VS Code with a Mermaid extension)

## Scan pipeline
```mermaid
flowchart LR
  U[User submits text/URL/email/file] --> V[Validate: size, magic bytes, consent]
  V --> X[Extract: OCR / PDF / DOCX / speech]
  X --> R[User reviews extracted text]
  R --> M[MultiScan: rules + URL features + ML]
  M --> I[IdentityGraph: entities, claim vs contact checks]
  I --> S[(Save scan + entities, if allowed)]
  S --> T[ThreatChain: link user's own events]
  T --> C[Consequence AI]
  C --> E[Evidence Engine: report]
  E --> A[Safety Action Engine]
  A --> O[Result + report + export]
```

## Deployment
```mermaid
flowchart TB
  V[Vercel frontend] -- HTTPS / API --> R[Render FastAPI backend]
  R --> M[Rules + extraction + ML modules]
  R --> DB[(Supabase PostgreSQL)]
  R -.optional.-> Redis[(Upstash Redis)]
```

## Database (ER)
```mermaid
erDiagram
  users ||--o{ consent_records : has
  users ||--o{ analyses : owns
  users ||--o{ entities : owns
  users ||--o{ trusted_contacts : records
  users ||--o{ dismissed_links : reviews
  analyses ||--o{ analysis_entities : mentions
  entities ||--o{ analysis_entities : appears_in
  audit_events }o..o| users : "user_id (no FK, anonymised on delete)"
```
