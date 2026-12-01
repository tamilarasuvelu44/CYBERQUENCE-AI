# ---- stage 1: build the React app ----
FROM node:20-alpine AS web
WORKDIR /web
COPY frontend/package.json frontend/package-lock.json* ./
RUN npm install --no-audit --no-fund
COPY frontend/ .
RUN npm run build

# ---- stage 2: API + built frontend in one small non-root image ----
FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 FRONTEND_DIST=/app/static ENVIRONMENT=production
WORKDIR /app
RUN useradd --create-home --uid 10001 appuser
COPY backend/requirements.txt backend/requirements-multimodal.txt ./
RUN pip install --no-cache-dir -r requirements.txt
# OCR + speech engines are large (~1 GB). Enable with: docker compose build --build-arg INSTALL_MULTIMODAL=true
ARG INSTALL_MULTIMODAL=false
RUN if [ "$INSTALL_MULTIMODAL" = "true" ]; then pip install --no-cache-dir -r requirements-multimodal.txt; fi
COPY backend/ .
COPY --from=web /web/dist /app/static
RUN python -m ml.train && chown -R appuser:appuser /app
USER appuser
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=40s \
  CMD python -c "import urllib.request,os;urllib.request.urlopen('http://127.0.0.1:'+os.environ.get('PORT','8000')+'/api/health/ready')" || exit 1
# migrate, then serve. --proxy-headers lets rate limiting and audit see the real client IP behind the platform's proxy.
CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --proxy-headers --forwarded-allow-ips='*'"]
