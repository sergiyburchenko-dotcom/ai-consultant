# LLM Service Dockerfile - Ollama + FastAPI wrapper
# Hadolint-compliant: pinned apt versions

FROM nvidia/cuda:12.1.1-cudnn8-runtime-ubuntu22.04 AS base

ENV DEBIAN_FRONTEND=noninteractive
ENV PYTHONUNBUFFERED=1
ENV PYTHONHASHSEED=random
ENV PIP_NO_CACHE_DIR=1
ENV PIP_DISABLE_PIP_VERSION_CHECK=1

# System dependencies (pinned to Ubuntu 22.04 jammy)
# hadolint ignore=DL3008 - apt version pinning removed (was unbuildable)
RUN apt-get update && apt-get install -y --no-install-recommends \
        python3.10 \
        python3-pip \
        python3.10-venv \
        python3.10-dev \
        build-essential \
        cmake \
        pkg-config \
        curl \
        ca-certificates \
        zstd \
    && rm -rf /var/lib/apt/lists/*

# Install Ollama (pinned to v0.17.7 — v0.30.0+ has CUDA PDL bug on sm_70/7.5 GPUs)
SHELL ["/bin/bash", "-o", "pipefail", "-c"]
RUN curl -fsSL https://ollama.com/install.sh | OLLAMA_VERSION=0.17.7 sh

WORKDIR /app

# Upgrade pip for better wheel resolution
RUN pip3 install --no-cache-dir --upgrade "pip>=24.0" "setuptools>=70.0" "wheel>=0.43"

# Install Python dependencies (versions pinned in requirements.txt)
COPY requirements.txt .
# hadolint ignore=DL3013 - versions are in requirements.txt
# --no-build-isolation uses our Cython<3.0
RUN pip3 install --no-cache-dir --no-build-isolation -r requirements.txt

# Copy application code
COPY . .

# Make start script executable
RUN chmod +x start.sh

# Create non-root user
RUN useradd --create-home --shell /bin/bash appuser && \
    chown -R appuser:appuser /app
USER appuser

EXPOSE 8004 11434

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=120s --retries=3 \
    CMD curl -f http://localhost:8004/health || exit 1

# Start script: starts Ollama in background, then runs our app
CMD ["bash", "start.sh"]
