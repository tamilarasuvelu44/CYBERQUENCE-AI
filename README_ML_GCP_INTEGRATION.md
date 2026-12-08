
# CYBERQUENCE AI — ML and GCP integration patch

This is an overlay patch for the project ZIP you supplied. It preserves the existing React + FastAPI app and its user accounts, analysis pipeline, evidence reports and SQLAlchemy database.

## What this patch adds

- Three local ML artifact slots: message, URL and screenshot OCR.
- Training scripts with grouped hold-out evaluation.
- Screenshot OCR dataset preparation using the project's existing RapidOCR pipeline.
- A dedicated URL classifier connected to the existing URL analyzer.
- A screenshot OCR classifier connected to the existing `image -> OCR -> multimodal analysis` flow.
- An authenticated `/api/ml/status` endpoint.
- A Cloud Run + Cloud SQL PostgreSQL deployment guide.
- Optional OCR-only Docker build support.

## Apply the patch

1. Extract your original `CYBERQUENCE AI.zip`.
2. Extract this patch ZIP into the same project root, allowing files to merge/overwrite when prompted.
3. Open a PowerShell terminal in the `CYBERQUENCE AI/backend` folder.
4. Activate your existing virtual environment or create a new one.
5. Install core dependencies and OCR dependencies:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pip install -r requirements-ocr.txt
```

If the existing project environment already works, do not recreate it; just install `requirements-ocr.txt` if not installed.

## Prepare datasets

- Use `ml/data/README_DATASETS.md`.
- Create `ml/data/messages.csv` with `text,label,campaign` (or use the bundled synthetic fallback for a smoke test).
- Create `ml/data/urls.csv` with `url,label,domain_group`.
- Put authorized screenshots into `ml/data/screenshot_images/legitimate/<site_group>/` and `ml/data/screenshot_images/phishing/<site_group>/`.
- Use verified labels and ensure the same domain/site/campaign does not appear in both classes or across grouped train/test partitions.

## Train locally

From `backend/`:

```powershell
python -m ml.prepare_screenshots
python -m ml.train_all
```

The script writes:
- `models/text_clf.joblib`
- `models/url_clf.joblib`
- `models/screenshot_clf.joblib`
- corresponding `.meta.json` files with evaluation metrics and dataset provenance

The bundled message dataset is synthetic. Its scores are a pipeline check, not real-world performance. Do not claim production accuracy until evaluated on a separately sourced and independently labelled test set.

## Download and test URLBERT Tiny v4 independently

Before integrating the checkpoint into the application, install its optional
dependencies and download it locally from `backend/`:

```powershell
pip install -r requirements-transformer.txt
python -c "from huggingface_hub import snapshot_download; snapshot_download(repo_id='CrabInHoney/urlbert-tiny-v4-phishing-classifier', local_dir='models/urlbert_tiny_v4')"
Get-ChildItem "models\urlbert_tiny_v4" -Force
python test_pretrained_url.py
```

This only downloads and runs the standalone smoke test; it does not change the
application model loader. The model card reports its own dataset evaluation
metrics, which are not a guarantee of real-world detection performance.

## Test locally

From `backend/`:

```powershell
pytest
uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000/docs` (development docs) or use the existing React frontend. The existing Scanner page already calls `/api/analyze/url`, `/api/analyze/text` and `/api/analyze/multimodal`; no new frontend screen is required for the first integration.

After logging in, call `GET /api/ml/status` to verify which model artifacts are present.

## GCP

Follow `docs/GCP_CLOUD_RUN.md`. The selected design is Cloud Run + Cloud SQL PostgreSQL because the existing application uses relational SQLAlchemy models. GCP resources are billable; create a budget alert and inspect current pricing before provisioning Cloud SQL.

## Important limitations

- URL model: offline character-level URL classifier; it never visits or resolves submitted URLs.
- Screenshot model: independent OCR-text classifier; it does not inspect visual layout, logos or colours.
- Text model: uses the existing synthetic corpus until you supply a verified real dataset.
- Missing model artifacts fall back to the existing rules-only or shared text-model behavior instead of breaking the application.
