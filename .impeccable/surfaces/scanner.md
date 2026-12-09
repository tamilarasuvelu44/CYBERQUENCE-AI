## Direction contract

MODE: Operate.

THESIS: Users can examine a URL, message, screenshot, or other supported file and understand the backend's evidence without treating a risk label as proof.

OWN-WORLD: A focused dark cybersecurity workspace within the existing authenticated shell. Cyan identifies the active path and primary actions; semantic colors always accompany readable labels.

STORY: Choose one analysis mode, submit content to its existing endpoint, review any extracted text before analysis, then inspect the returned label, score, confidence, evidence, uncertainty, and report link when saved.

FIRST VIEWPORT: Four primary modes (URL, text, screenshot, multi-scan), a concise statement of what is processed, and the selected mode's labeled input and action. Existing email, PDF, DOCX/TXT, and audio inputs remain accessible.

FORM: Use the existing `/analyze/text`, `/analyze/url`, `/analyze/email`, `/extract/*`, and `/analyze/multimodal` contracts. Multi-scan calls URL and text analysis independently and stages screenshots through extraction and user review. The API has no combined multi-scan verdict.

FINISH: Validate inputs before requests, preserve them on errors, validate response shapes, show loading/error/empty states, support keyboard file selection as well as drag-and-drop, and never open submitted URLs or decoded QR contents.
