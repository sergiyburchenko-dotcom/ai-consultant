# TTS Service Dockerfile - Silero
# Hadolint-compliant: pinned FROM + apt versions

FROM python:3.10.13-slim-bookworm AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONHASHSEED=random \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    TORCH_HOME=/app/.cache/torch \
    HF_HOME=/app/.cache/huggingface

# System dependencies (pinned to Debian bookworm stable)
# hadolint ignore=DL3008 - apt version pinning removed (was unbuildable)
RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential \
        cmake \
        pkg-config \
        curl \
        ca-certificates \
        ffmpeg \
        libavformat-dev \
        libavcodec-dev \
        libavdevice-dev \
        libavutil-dev \
        libavfilter-dev \
        libswscale-dev \
        libswresample-dev \
        libsndfile1 \
        git \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Upgrade pip for better wheel resolution
RUN pip install --no-cache-dir --upgrade "pip>=24.0" "setuptools>=70.0" "wheel>=0.43" "Cython<3.0"

# Install Python deps (versions pinned in requirements.txt)
COPY requirements.txt .
# hadolint ignore=DL3013 - versions are in requirements.txt
# --no-build-isolation uses our Cython<3.0
RUN pip install --no-cache-dir --no-build-isolation -r requirements.txt

# Copy code
COPY . .

# Pre-download Silero model (~100MB) as root
RUN mkdir -p /app/.cache/torch/hub && \
    python3 -c "import torch; torch.hub.load(repo_or_dir='snakers4/silero-models', model='silero_tts', language='uk', speaker='v4_uk', trust_repo=True)" || true

# Download Piper Ukrainian female voice model (Lada)
RUN mkdir -p /app/models/piper && \
    curl -sfL -o /app/models/piper/uk_UA-lada-x_low.onnx \
      "https://huggingface.co/rhasspy/piper-voices/resolve/v1.0.0/uk/uk_UA/lada/x_low/uk_UA-lada-x_low.onnx?download=true" && \
    curl -sfL -o /app/models/piper/uk_UA-lada-x_low.onnx.json \
      "https://huggingface.co/rhasspy/piper-voices/resolve/v1.0.0/uk/uk_UA/lada/x_low/uk_UA-lada-x_low.onnx.json?download=true" && \
    echo "Piper Lada model downloaded" && \
    ls -la /app/models/piper/

# Non-root user
RUN useradd --create-home --shell /bin/bash appuser && \
    chown -R appuser:appuser /app
USER appuser

EXPOSE 8003

HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
    CMD curl -f http://localhost:8003/health || exit 1

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8003", "--workers", "1"]
