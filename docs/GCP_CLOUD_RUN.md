
# CYBERQUENCE AI — Google Cloud Run + Cloud SQL deployment

This project already uses SQLAlchemy with relational tables and PostgreSQL in production. Use Cloud SQL for PostgreSQL, not a second Firestore database. Uploaded files are extracted and discarded by the current app; this integration does not add screenshot retention.

## Before deploying

1. Train all three ML models locally (see `backend/ml/data/README_DATASETS.md`).
2. Confirm these artifacts exist:
   - `backend/models/text_clf.joblib`
   - `backend/models/url_clf.joblib`
   - `backend/models/screenshot_clf.joblib`
3. Confirm the matching `.meta.json` files exist.
4. Run the backend tests and build the frontend.
5. Review Google Cloud pricing. Cloud Run may scale to zero, but Cloud SQL is a billable database resource and normally continues to incur charges while provisioned. Set a billing budget alert.

## 1. Configure project and APIs

Use one region for Cloud Run, Artifact Registry and Cloud SQL. Example: `asia-south1` (Mumbai).

```powershell
gcloud auth login
gcloud config set project YOUR_PROJECT_ID

gcloud services enable `
  run.googleapis.com `
  cloudbuild.googleapis.com `
  artifactregistry.googleapis.com `
  sqladmin.googleapis.com `
  secretmanager.googleapis.com
```

Create an Artifact Registry repository:

```powershell
gcloud artifacts repositories create cyberquence `
  --repository-format=docker `
  --location=asia-south1
```

## 2. Create Cloud SQL PostgreSQL

Create the instance in the Cloud Console after reviewing the current region/edition/CPU/storage pricing. A small development instance is enough for a controlled prototype; choose the size in the Console rather than copying a possibly unsuitable tier.

Create:
- PostgreSQL instance: `cyberquence-db`
- Database: `cyberquence`
- Database user: `cq_app` (not the database superuser)

Keep backups enabled for any data you need. Restrict network access; Cloud Run connects through its configured Cloud SQL connection.

Find the instance connection name:

```powershell
gcloud sql instances describe cyberquence-db --format="value(connectionName)"
```

It looks like `YOUR_PROJECT_ID:asia-south1:cyberquence-db`.

## 3. Create the Cloud Run runtime service account

```powershell
gcloud iam service-accounts create cyberquence-runner
```

Grant Cloud SQL client access:

```powershell
gcloud projects add-iam-policy-binding YOUR_PROJECT_ID `
  --member="serviceAccount:cyberquence-runner@YOUR_PROJECT_ID.iam.gserviceaccount.com" `
  --role="roles/cloudsql.client"
```

Do not grant Owner or Editor to the runtime account.

## 4. Store secrets in Secret Manager

Create secrets for:
- `cyberquence-secret-key`: a newly generated random SECRET_KEY (at least 32 characters).
- `cyberquence-database-url`: a SQLAlchemy PostgreSQL URL using the Cloud SQL Unix socket.

Example URL shape (URL-encode reserved characters in the password):
```
postgresql+psycopg://cq_app:URL_ENCODED_PASSWORD@/cyberquence?host=/cloudsql/PROJECT:REGION:INSTANCE
```

Use the Cloud Console Secret Manager UI to create the secret versions, or use `gcloud secrets create` and `gcloud secrets versions add --data-file=...`. Do not commit secrets or paste them into source files.

Grant the runtime service account access to these two secrets:

```powershell
gcloud secrets add-iam-policy-binding cyberquence-secret-key `
  --member="serviceAccount:cyberquence-runner@YOUR_PROJECT_ID.iam.gserviceaccount.com" `
  --role="roles/secretmanager.secretAccessor"

gcloud secrets add-iam-policy-binding cyberquence-database-url `
  --member="serviceAccount:cyberquence-runner@YOUR_PROJECT_ID.iam.gserviceaccount.com" `
  --role="roles/secretmanager.secretAccessor"
```

## 5. Build the container with OCR enabled

The standard Dockerfile already builds the React frontend and copies the FastAPI backend. The `INSTALL_OCR` build argument installs RapidOCR and OpenCV without pulling in the separate speech-recognition stack.

The trained artifacts in `backend/models/` are included in the Docker build context.

```powershell
gcloud builds submit --config cloudbuild-ocr.yaml .
```

The build tag is:
`asia-south1-docker.pkg.dev/YOUR_PROJECT_ID/cyberquence/cyberquence-ai:BUILD_ID`

Use the actual image tag printed by Cloud Build for deployment.

## 6. Deploy to Cloud Run

Attach your Cloud SQL instance, service account and secrets. Replace the placeholders:

```powershell
gcloud run deploy cyberquence-ai `
  --image asia-south1-docker.pkg.dev/YOUR_PROJECT_ID/cyberquence/cyberquence-ai:YOUR_BUILD_TAG `
  --region asia-south1 `
  --platform managed `
  --add-cloudsql-instances YOUR_PROJECT_ID:asia-south1:cyberquence-db `
  --service-account cyberquence-runner@YOUR_PROJECT_ID.iam.gserviceaccount.com `
  --set-env-vars ENVIRONMENT=production,ALLOWED_HOSTS=*.run.app,CORS_ORIGINS=,COOKIE_SECURE=true `
  --set-secrets SECRET_KEY=cyberquence-secret-key:latest,DATABASE_URL=cyberquence-database-url:latest `
  --memory 2Gi `
  --cpu 1 `
  --min 0 `
  --max 3 `
  --concurrency 20 `
  --timeout 120 `
  --allow-unauthenticated
```

`ALLOWED_HOSTS=*.run.app` permits the default Cloud Run hostname. After deployment, tighten this to the exact assigned host (without `https://` or a trailing slash) if you use the default service URL. `--allow-unauthenticated` permits the browser to reach the login/register UI; the application still enforces its own user authentication on protected API routes. Keep admin operations protected by the app's existing role checks.

The app's production configuration refuses to start with SQLite and requires a strong SECRET_KEY. Cloud SQL is mounted at `/cloudsql/INSTANCE_CONNECTION_NAME`; the URL above uses psycopg's `host` query parameter for that socket.

## 7. Verify deployment

Open the Cloud Run service URL:
- `/api/health`
- `/api/health/ready`
- `/` for the React frontend

Log in and test:
- `/api/analyze/url`
- `/api/analyze/text`
- upload a screenshot in Scanner (OCR enabled)
- check the returned result's `model_version`
- verify the ML status endpoint `/api/ml/status` while logged in

Read logs:

```powershell
gcloud run services logs read cyberquence-ai --region asia-south1 --limit 100
```

## Operational notes

- Cloud Run containers are ephemeral. Do not use local SQLite or local disk as persistent storage.
- Cloud SQL is the persistent database for this existing SQLAlchemy schema.
- The three model artifacts are deployed inside the container image and are read-only inference assets. Retraining remains local: train, evaluate, then redeploy a new image.
- The screenshot ML model uses OCR text only. It is not a visual neural network and does not assess logos/layout.
- The existing app discards uploaded files after extraction. Do not add bucket retention without a deliberate privacy and retention design.
- Set Cloud Run min instances to zero for a prototype that can tolerate cold starts. OCR model initialization can add first-request latency.
- Re-check prices, quotas and supported regions before creating billable resources.
