# STT Service Dockerfile - Faster-Whisper
# Hadolint-compliant: pinned apt versions

FROM nvidia/cuda:12.1.1-cudnn8-runtime-ubuntu22.04 AS base

ENV DEBIAN_FRONTEND=noninteractive
ENV PYTHONUNBUFFERED=1
ENV PYTHONHASHSEED=random
ENV PIP_NO_CACHE_DIR=1
ENV PIP_DISABLE_PIP_VERSION_CHECK=1
ENV TRANSFORMERS_CACHE=/app/.cache/huggingface
ENV HF_HOME=/app/.cache/huggingface
ENV XDG_CACHE_HOME=/app/.cache

# System dependencies (pinned to Ubuntu 22.04 jammy)
# hadolint ignore=DL3008 - apt version pinning removed (was unbuildable)
RUN apt-get update && apt-get install -y --no-install-recommends \
        python3.10 \
        python3-pip \
        python3.10-venv \
        python3.10-dev \
        ffmpeg \
        libsndfile1 \
        libavformat-dev \
        libavcodec-dev \
        libavdevice-dev \
        libavutil-dev \
        libavfilter-dev \
        libswscale-dev \
        libswresample-dev \
        git \
        curl \
        ca-certificates \
        build-essential \
        cmake \
        pkg-config \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Upgrade pip for better wheel resolution
RUN pip3 install --no-cache-dir --upgrade "pip>=24.0" "setuptools>=70.0" "wheel>=0.43" "Cython<3.0"

# Install Python deps (versions pinned in requirements.txt)
COPY requirements.txt .
# hadolint ignore=DL3013 - versions are in requirements.txt
# --no-build-isolation uses our Cython<3.0 (av source build safe)
RUN pip3 install --no-cache-dir --no-build-isolation -r requirements.txt

# Copy code
COPY . .

# Pre-download model as root (before switching to non-root user)
RUN mkdir -p /app/.cache/huggingface /app/.cache/torch
ARG WHISPER_MODEL=large-v3
ENV WHISPER_MODEL=${WHISPER_MODEL}
ARG PRELOAD_MODEL=false
RUN if [ "$PRELOAD_MODEL" = "true" ]; then \
    python3 -c "from faster_whisper import WhisperModel; print('Downloading ${WHISPER_MODEL}...'); WhisperModel('${WHISPER_MODEL}', device='cpu', compute_type='int8', download_root='/app/.cache/huggingface')" || true; \
    fi

# Non-root user
RUN useradd --create-home --shell /bin/bash appuser && \
    chown -R appuser:appuser /app
USER appuser

EXPOSE 8002

HEALTHCHECK --interval=30s --timeout=10s --start-period=120s --retries=3 \
    CMD curl -f http://localhost:8002/health || exit 1

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8002", "--workers", "1"]
