FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 ENVIRONMENT=production OMP_THREAD_LIMIT=1 OMP_NUM_THREADS=1
WORKDIR /app
RUN useradd --create-home --uid 10001 appuser
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/*
COPY backend/requirements.txt backend/requirements-ocr.txt backend/requirements-multimodal.txt ./
RUN pip install --no-cache-dir -r requirements.txt
RUN pip install --no-cache-dir -r requirements-ocr.txt
RUN python -c "import tesserocr; print('Bundled CPU OCR fallback ready')"
COPY backend/requirements-transformer.txt ./
RUN pip install --no-cache-dir --extra-index-url https://download.pytorch.org/whl/cpu -r requirements-transformer.txt
ARG INSTALL_MULTIMODAL=false
RUN if [ "$INSTALL_MULTIMODAL" = "true" ]; then pip install --no-cache-dir -r requirements-multimodal.txt; fi
COPY backend/ .
RUN python -c "from tesserocr import PyTessBaseAPI; api=PyTessBaseAPI(path='/app/models/tessdata', lang='eng'); api.End(); print('English OCR data ready')"
RUN chown -R appuser:appuser /app
USER appuser
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=40s \
  CMD python -c "import urllib.request,os;urllib.request.urlopen('http://127.0.0.1:'+os.environ.get('PORT','8000')+'/api/health/ready')" || exit 1
# migrate, then serve. --proxy-headers lets rate limiting and audit see the real client IP behind the platform's proxy.
CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --proxy-headers --forwarded-allow-ips='*'"]
