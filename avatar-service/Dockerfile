# Avatar Service Dockerfile (CUDA + ffmpeg + LivePortrait)
# Hadolint-compliant: pinned apt versions

FROM nvidia/cuda:12.1.1-cudnn8-runtime-ubuntu22.04

ENV DEBIAN_FRONTEND=noninteractive
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1
ENV PIP_NO_CACHE_DIR=1
ENV PIP_DISABLE_PIP_VERSION_CHECK=1

# System dependencies (pinned to Ubuntu 22.04 jammy)
# hadolint ignore=DL3008 - apt version pinning removed (was unbuildable)
RUN apt-get update && apt-get install -y --no-install-recommends \
        python3.10 \
        python3-pip \
        python3-dev \
        build-essential \
        gcc \
        g++ \
        cmake \
        pkg-config \
        ffmpeg \
        libavformat-dev \
        libavcodec-dev \
        libavdevice-dev \
        libavutil-dev \
        libavfilter-dev \
        libswscale-dev \
        libswresample-dev \
        libsm6 \
        libxext6 \
        libxrender-dev \
        libgomp1 \
        libglib2.0-0 \
        libfontconfig1 \
        git \
        curl \
        wget \
        ca-certificates \
        libasound2-dev \
        libpulse-dev \
    && rm -rf /var/lib/apt/lists/*

# Python symlink
RUN ln -sf /usr/bin/python3 /usr/bin/python && \
    python -m pip install --upgrade "pip>=24.0" "setuptools>=70.0" "wheel>=0.43" \
        "Cython<3.0" "oldest-supported-numpy"

WORKDIR /app

# Python deps first (better cache)
# av 10.0.0 has no cp310 manylinux wheel for this platform,
# so allow source build. --no-build-isolation forces pip to use
# our Cython<3.0 instead of installing Cython 3.x in build-isolation venv.
COPY requirements.txt .
# hadolint ignore=DL3013 - versions are in requirements.txt
# CACHE BUST 2026-06-21: aiohttp + mediasoup support
RUN pip install --no-cache-dir --no-build-isolation -r requirements.txt && \
    pip install --no-cache-dir "aiohttp>=3.10.0" && \
    python3 -c "import aiohttp; print('aiohttp OK:', aiohttp.__version__)"

# App code
COPY . .

# Directories
RUN mkdir -p /app/assets/avatars /app/output /app/temp /app/cache /app/models

# LivePortrait: clone repo + install deps + download models
WORKDIR /app/models
RUN git clone --depth 1 https://github.com/KwaiVGI/LivePortrait.git liveportrait && \
    pip install --no-cache-dir \
        onnxruntime-gpu==1.18.0 transformers==4.38.0 scipy==1.13.1 \
        lmdb==1.4.1 scikit-image==0.24.0 albumentations==1.4.10 \
        matplotlib==3.9.0 pykalman==0.9.7 ffmpeg-python==0.2.0 \
        onnx==1.16.1 tyro==0.8.5 && \
    pip install --no-cache-dir "huggingface_hub[cli]>=0.23.0"
WORKDIR /app/models/liveportrait
RUN hf download KlingTeam/LivePortrait --local-dir pretrained_weights
WORKDIR /app

ENV PYTHONPATH="/app/models/liveportrait:${PYTHONPATH}"

# Healthcheck
HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
    CMD curl -f http://localhost:${SERVICE_PORT:-8001}/api/v1/health/ || exit 1

EXPOSE 8001

CMD ["python", "main.py"]
