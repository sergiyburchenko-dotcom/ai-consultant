# Avatar Service Dockerfile (CUDA + ffmpeg + LivePortrait)
# Hadolint-compliant: pinned apt versions

FROM nvidia/cuda:12.1.1-cudnn8-runtime-ubuntu22.04

ENV DEBIAN_FRONTEND=noninteractive
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1
ENV PIP_NO_CACHE_DIR=1
ENV PIP_DISABLE_PIP_VERSION_CHECK=1

# System dependencies (pinned to Ubuntu 22.04 jammy)
RUN apt-get update && apt-get install -y --no-install-recommends \
        python3.10=3.10.12-1~22.04.7 \
        python3-pip=23.0.1+dfsg-1ubuntu0.1 \
        python3-dev=3.10.12-1~22.04.7 \
        build-essential=12.9ubuntu2 \
        gcc=4:11.2.0-1ubuntu1 \
        g++=4:11.2.0-1ubuntu1 \
        ffmpeg=7:4.4.2-0ubuntu0.22.04.1 \
        libsm6=2:1.2.3-1build2 \
        libxext6=2:1.3.4-1build1 \
        libxrender-dev=1:0.9.10-1build5 \
        libgomp1=11.2.0-19ubuntu1 \
        libglib2.0-0=2.72.4-0ubuntu2.4 \
        libfontconfig1=2.13.1-4ubuntu3 \
        git=1:2.34.1-1ubuntu1.11 \
        curl=7.81.0-1ubuntu1.20 \
        wget=1.21.2-2ubuntu1.1 \
        ca-certificates=20230311ubuntu0.22.04.1 \
        libasound2-dev=1.2.6.1-1ubuntu1.3 \
        libpulse-dev=1:15.99.1+dfsg1-1ubuntu2.2 \
    && rm -rf /var/lib/apt/lists/*

# Python symlink
RUN ln -sf /usr/bin/python3 /usr/bin/python && \
    python -m pip install --upgrade pip==23.0.1 setuptools==69.0.3 wheel==0.42.0

WORKDIR /app

# Python deps first (better cache)
COPY requirements.txt .
# hadolint ignore=DL3013 - versions are in requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

# App code
COPY . .

# Directories
RUN mkdir -p /app/assets/avatars /app/output /app/temp /app/cache /app/models

# Healthcheck
HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
    CMD curl -f http://localhost:${SERVICE_PORT:-8001}/api/v1/health/ || exit 1

EXPOSE 8001

CMD ["python", "main.py"]
