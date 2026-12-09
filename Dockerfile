FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# Install application dependencies.
COPY requirements.txt .

RUN python -m pip install --upgrade pip \
    && pip install -r requirements.txt

# Create an unprivileged application user and data directory.
RUN groupadd --system maurya \
    && useradd --system \
       --gid maurya \
       --home-dir /app \
       --shell /usr/sbin/nologin \
       maurya \
    && mkdir -p /app/data \
    && chown -R maurya:maurya /app

# Copy application source.
COPY --chown=maurya:maurya app/ ./app/
COPY --chown=maurya:maurya docker/ ./docker/

# Runtime configuration.
ENV HOST=0.0.0.0 \
    PORT=8000

EXPOSE 8000

USER maurya

# Container health check.
HEALTHCHECK \
    --interval=30s \
    --timeout=5s \
    --start-period=20s \
    --retries=3 \
    CMD ["python", "docker/healthcheck.py"]

# Run the ASGI application.
CMD ["sh", "-c", "exec uvicorn app.main:app --host ${HOST:-0.0.0.0} --port ${PORT:-8000}"]