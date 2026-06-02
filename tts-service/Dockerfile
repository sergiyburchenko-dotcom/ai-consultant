# TTS Service Dockerfile - Silero
# Hadolint-compliant: pinned FROM + apt versions

FROM python:3.10.13-slim-bookworm AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONHASHSEED=random \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    TORCH_HOME=/root/.cache/torch

# System dependencies (pinned to Debian bookworm stable)
RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential=12.9 \
        curl=7.88.1-10+deb12u7 \
        ca-certificates=20230311 \
        ffmpeg=7:5.1.4-0+deb12u1 \
        libsndfile1=1.2.2-1+deb12u1 \
        git=1:2.39.5-0+deb12u2 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install Python deps (versions pinned in requirements.txt)
COPY requirements.txt .
# hadolint ignore=DL3013 - versions are in requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

# Copy code
COPY . .

# Pre-download Silero model (optional, ~100MB)
ARG PRELOAD_MODEL=false
RUN if [ "$PRELOAD_MODEL" = "true" ]; then \
    python3 -c "import torch; torch.hub.load(repo_or_dir='snakers4/silero-models', model='silero_tts', language='uk', speaker='v4_uk', trust_repo=True)" || true; \
    fi

# Non-root user
RUN useradd --create-home --shell /bin/bash appuser && \
    chown -R appuser:appuser /app
USER appuser

EXPOSE 8003

HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
    CMD curl -f http://localhost:8003/health || exit 1

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8003", "--workers", "1"]
