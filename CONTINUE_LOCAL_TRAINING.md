# Continue CYBERQUENCE AI local ML training

## 1. Merge this patch
Extract this ZIP into the root of the existing CYBERQUENCE AI project and merge folders.
Back up the project before overwriting files.

## 2. Run commands
Open PowerShell in `backend/`:

```powershell
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pip install -r requirements-ocr.txt
pytest -q tests/test_ml_training_splits.py
```

If you have not created the virtual environment yet:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pip install -r requirements-ocr.txt
```

## 3. Prepare real labelled data
Follow `ml/data/README_DATASETS.md`.
- `ml/data/messages.csv`: text,label,campaign
- `ml/data/urls.csv`: url,label,domain_group
- `ml/data/screenshot_images/legitimate/<site_group>/...`
- `ml/data/screenshot_images/phishing/<site_group>/...`

Give every screenshot and URL row a stable source/domain/campaign group. The trainer now refuses to make a row-level random split when a grouping column is present but contains fewer than four unique groups or blank group names.

## 4. Train locally
```powershell
python -m ml.prepare_screenshots
python -m ml.train_all
```

## 5. Inspect outputs
Check:
- `models/text_clf.joblib` and `models/text_clf.meta.json`
- `models/url_clf.joblib` and `models/url_clf.meta.json`
- `models/screenshot_clf.joblib` and `models/screenshot_clf.meta.json`

Review each metadata file. Keep source dates, licences and label criteria in your research log. Synthetic examples and tiny demonstration datasets are for software tests only; do not use their metrics as project performance claims.

## 6. Run the app
```powershell
uvicorn app.main:app --reload
```
Sign in to the existing frontend, then check `GET /api/ml/status` in the API docs. The endpoint requires authentication.

Do not deploy to GCP until training uses real, labelled datasets, the model metrics are reviewed, and the complete existing backend test suite passes.
