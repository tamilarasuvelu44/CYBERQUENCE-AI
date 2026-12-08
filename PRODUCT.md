# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

College students, educators, developers, cybersecurity analysts, and general users evaluating suspicious URLs, messages, screenshots, documents, and transcripts.

## Product Purpose

CYBERQUENCE AI explains suspicious digital content, connects related threat signals, and suggests safer next steps. It combines rules and available ML models with consequence and evidence analysis rather than presenting a model result as proof.

## Positioning

An explainable, consequence-aware digital-safety investigation platform: users can submit multiple types of input, review extracted evidence, understand uncertainty, trace threat relationships, and export or save reports.

## Operating Context

The primary workflow runs as a secure account-based web application. The React frontend communicates with a FastAPI backend through same-origin `/api` endpoints, with uploads processed and discarded according to the existing privacy controls. The backend uses SQLite in development and PostgreSQL or the existing Supabase-backed configuration in deployment.

## Capabilities and Constraints

- Existing modules analyze text, URLs, email, screenshots and other extracted content.
- Existing report, identity, threat-chain, consequence, safety, history, authentication, and privacy workflows must be preserved.
- Predictions and confidence must reflect the actual API response; the interface must not fabricate model stages or percentages.
- ML and OCR behavior must remain aligned with the existing implementation.
- Supabase is the existing cloud database service; Upstash Redis is used only where already configured.
- Render hosts the FastAPI backend and Vercel hosts the frontend.
- No database schema changes or credential changes are inferred from this redesign.

## Brand Commitments

- Name: CYBERQUENCE AI
- Visual intent: professional AI cybersecurity / SOC platform, futuristic but readable.
- Product voice: direct, evidence-led, cautious, and transparent about uncertainty.
- Existing category palette: deep navy, cyan, blue, violet, and strong but restrained semantic colors.

## Evidence on Hand

- Existing React/Vite/Tailwind frontend and 3D hero components.
- Existing FastAPI routes for authentication, analysis, extraction, dashboard, reports, privacy, identity, and threat chains.
- Existing URL, text, screenshot, extraction, fusion, evidence, consequence, and safety modules.
- Existing ML model artifacts and tests.
- No verified deployment claims, customer proof, or external benchmarks are assumed.

## Product Principles

- Evidence before verdict.
- Preserve working workflows while improving hierarchy and feedback.
- Show uncertainty honestly.
- Keep user-controlled uploads separate from persistent history.
- Treat sample and illustrative data as explicitly labeled demo data.
