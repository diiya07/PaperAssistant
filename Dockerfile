# Untested template: build and test locally before relying on it.
FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
RUN useradd --create-home --uid 10001 app
WORKDIR /app
COPY requirements.txt requirements.lock* ./
# Exact pins when requirements.lock exists (bash scripts/make_lock.sh), bounded ranges otherwise.
RUN if [ -f requirements.lock ]; then pip install -r requirements.lock; else pip install -r requirements.txt; fi
COPY --chown=app:app . .
USER app
EXPOSE 8501
HEALTHCHECK --interval=30s CMD python -c "import urllib.request as u; u.urlopen('http://localhost:8501/_stcore/health')"
# Saved history (PERSISTENT_HISTORY=1) needs a writable, encrypted volume:  -v paper_data:/data -e HISTORY_DB=/data/history.sqlite3
# See deploy/auth/README.md. Pass the key at runtime:  docker run -e GEMINI_API_KEY=... -p 127.0.0.1:8501:8501 --read-only --tmpfs /tmp ...
CMD ["python", "-m", "streamlit", "run", "app.py", "--server.address=0.0.0.0", "--server.port=8501"]
