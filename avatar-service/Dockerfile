# Avatar Service Dockerfile (CUDA + ffmpeg + LivePortrait)
FROM nvidia/cuda:12.2.0-cudnn8-runtime-ubuntu22.04

ENV DEBIAN_FRONTEND=noninteractive
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1
ENV PIP_NO_CACHE_DIR=1
ENV PIP_DISABLE_PIP_VERSION_CHECK=1

# System dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
        python3.10 python3-pip python3-dev \
        build-essential gcc g++ \
        ffmpeg libsm6 libxext6 libxrender-dev \
        libgomp1 libglib2.0-0 libfontconfig1 \
        git curl wget ca-certificates \
        libasound2-dev libpulse-dev \
    && rm -rf /var/lib/apt/lists/*

# Python symlink
RUN ln -sf /usr/bin/python3 /usr/bin/python && \
    python -m pip install --upgrade pip setuptools wheel

WORKDIR /app

# Python deps first (better cache)
COPY requirements.txt .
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
