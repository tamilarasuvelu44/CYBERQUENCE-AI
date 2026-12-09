# Design

<!-- impeccable:design-schema 1 -->

## Palette

- Ground: `#080D18`
- Sidebar: `#0C1423`
- Surface: `#111D30`
- Raised surface: `#17263B`
- Primary signal: `#00E5FF`
- Violet support: `#8B5CF6`
- Success: `#22C55E`
- Danger: `#EF4444`
- Primary text: `#F8FAFC`
- Muted text: `#A4B2C4`

## Typography

- Application shell: the existing Segoe UI/system sans stack.
- Landing: self-hosted IBM Plex Sans, with no external font request.
- Display: 680–740 weight, responsive sizing, tracking no tighter than `-0.04em`.
- Body copy: 14–18px with 1.6–1.75 line height; muted color reserved for supporting text.
- Monospace is limited to codes and technical identifiers.

## Components

- Primary actions use a cyan fill with dark text; secondary actions use a restrained border.
- Panels use the shared 14px radius and a low-contrast border.
- The public landing capabilities use full-width evidence rows rather than a repeated card grid.
- Architecture nodes describe deployment targets, not live service status.
- Product and navigation names remain plain text; no fabricated status, scan, or model metrics.

## Landing page

- Persuade mode: the hero pairs the requested product message and actions with a shield and neural-network visual.
- Capability copy distinguishes offline URL analysis, message analysis, screenshot OCR/QR extraction, and saved-scan relationships.
- The hero visual is lazy-loaded, kept lightweight, and replaced by a static SVG when motion is reduced or WebGL is unavailable.
- Architecture copy names the documented deployment targets without claiming they are currently deployed.

## Security dashboard

- The authenticated dashboard has its own collapsible workspace sidebar; other application routes retain the existing shared navigation.
- Summary counts, label distribution, daily activity, linked chains, and identifiers come from the signed-in user's existing dashboard endpoint. Recent scans use the existing history endpoint.
- Public API and database readiness are reported from their existing health checks. Admin model status is opt-in because its existing system endpoint may load the model; non-admin users see that model state is restricted.
- Per-user detection accuracy is not provided by the dashboard API and is shown as unavailable. Low-risk classifications are not presented as proof of safety.
- Loading, empty, and endpoint-error states remain explicit instead of substituting sample values.

## Scanner workspace

- The scanner's primary modes are URL, text, screenshot, and multi-scan; existing email, PDF, DOCX/TXT, and audio modes remain available.
- URL and text analysis use their current endpoints. Screenshot analysis keeps the existing extract, review/edit, then analyze sequence, with local preview and file validation.
- Multi-scan submits URL and message inputs independently and displays separate backend results. Screenshot OCR is reviewed before its existing multimodal request; no combined verdict is inferred.
- Result labels, risk scores, model scores, confidence, evidence, and limitations are rendered only from validated backend responses. URL input is never opened, and QR contents are displayed as text.
- Upload and request failures preserve the user's inputs and are shown beside the relevant field or result.

## Threat intelligence

- The authenticated view uses the signed-in user's existing dashboard aggregates and threat-chain endpoint only.
- Classification distribution and the 14-day activity chart describe saved scans, not all submissions or external threat activity.
- Linked scan groups are relationship signals, not confirmed campaigns or actor attribution. The existing API does not expose campaign-specific time-series data.
- Loading, empty, and endpoint-error states remain explicit; statistics are never filled with sample values.

## Scan history

- History uses the existing user-scoped endpoint, including its supported search, label, scan-type, date, and pagination parameters.
- Risk scores are displayed as triage values, not probabilities. Each row links to its existing evidence report; delete uses the existing endpoint.
- Table overflow remains horizontally scrollable on narrow screens so the date, type, result, score, preview, and actions stay readable.

## Model performance

- Per-model availability and loaded state come from the authenticated model-status endpoint. Inspection is opt-in because it may load installed models.
- Evaluation metrics appear only when returned by the admin system endpoint and are labeled with the report's dataset and split. Synthetic sanity-check results are not described as real-world accuracy.
- The current API does not expose per-modality evaluation, training metadata contents, or a confusion matrix; the interface says when those details are unavailable.

## Settings

- Profile, password, retention, history-saving, export, and deletion controls use their existing account and privacy endpoints.
- Service status comes from the public health and readiness checks. The dark theme is fixed in this release; notification preferences are not exposed by the current API and are not represented as working controls.

## Motion

- One restrained hero entrance and small hover responses support navigation and actions.
- Three-dimensional movement is slow and disabled for reduced-motion preferences.
- Reduced-motion users receive a static shield, with no animated decorative particles.

## Layout

- Landing content measure: 1180px.
- Desktop hero: two columns; tablet and mobile: stacked content.
- Capability rows and workflow steps collapse progressively to one column.
- Navigation links scroll horizontally on narrow screens without hiding the scanner action.
- The authenticated application shell remains governed by its existing layout.
