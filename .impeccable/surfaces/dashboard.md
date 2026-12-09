## Direction contract

THESIS: The signed-in user can understand their saved scan activity, current service readiness, and recent analysis outcomes without implying more certainty than the backend provides.

OWN-WORLD: The shared premium dark palette continues into a dense, calm SOC workspace with a dashboard-only collapsible sidebar, crisp borders, restrained cyan signals, and readable saved-data summaries.

STORY: Review account-scoped scan counts and trends, open recent reports, launch the existing scanner, and inspect service readiness. Admin-only model status is checked only on request because the existing endpoint may load the model.

FIRST VIEWPORT: A clear security overview with refresh and scanner actions, six evidence-led summary values, an explicit unavailable state for per-user accuracy, and the start of the actual saved-data distribution and activity panels.

FORM: Existing React layout, design tokens, card and status primitives, and Recharts. The dashboard and history endpoints remain unchanged; health uses the existing public checks. No notifications, sample statistics, or new API capabilities.

FINISH: Preserve the shared layout on non-dashboard routes. Support keyboard navigation and a compact mobile sidebar, label classifications in addition to color, and keep loading, empty, unavailable, and error states distinct.
