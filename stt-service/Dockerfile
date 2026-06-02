# STT Service Dockerfile - Faster-Whisper
# Hadolint-compliant: pinned apt versions

FROM nvidia/cuda:12.1.1-cudnn8-runtime-ubuntu22.04 AS base

ENV DEBIAN_FRONTEND=noninteractive
ENV PYTHONUNBUFFERED=1
ENV PYTHONHASHSEED=random
ENV PIP_NO_CACHE_DIR=1
ENV PIP_DISABLE_PIP_VERSION_CHECK=1

# System dependencies (pinned to Ubuntu 22.04 jammy)
RUN apt-get update && apt-get install -y --no-install-recommends \
        python3.10=3.10.12-1~22.04.7 \
        python3-pip=23.0.1+dfsg-1ubuntu0.1 \
        python3.10-venv=3.10.12-1~22.04.7 \
        ffmpeg=7:4.4.2-0ubuntu0.22.04.1 \
        libsndfile1=1.0.31-2ubuntu0.2 \
        git=1:2.34.1-1ubuntu1.11 \
        curl=7.81.0-1ubuntu1.20 \
        ca-certificates=20230311ubuntu0.22.04.1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install Python deps (versions pinned in requirements.txt)
COPY requirements.txt .
# hadolint ignore=DL3013 - versions are in requirements.txt
RUN pip3 install --no-cache-dir -r requirements.txt

# Copy code
COPY . .

# Pre-download model (optional - large!)
ARG WHISPER_MODEL=large-v3
ENV WHISPER_MODEL=${WHISPER_MODEL}
ARG PRELOAD_MODEL=false
RUN if [ "$PRELOAD_MODEL" = "true" ]; then \
    python3 -c "from faster_whisper import WhisperModel; print('Downloading ${WHISPER_MODEL}...'); WhisperModel('${WHISPER_MODEL}', device='cpu', compute_type='int8', download_root='/root/.cache/huggingface')" || true; \
    fi

# Non-root user
RUN useradd --create-home --shell /bin/bash appuser && \
    chown -R appuser:appuser /app
USER appuser

EXPOSE 8002

HEALTHCHECK --interval=30s --timeout=10s --start-period=120s --retries=3 \
    CMD curl -f http://localhost:8002/health || exit 1

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8002", "--workers", "1"]
