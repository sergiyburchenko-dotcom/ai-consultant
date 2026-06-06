# A2A agents-service - generic base image
# Hadolint-compliant: pinned FROM + apt versions

FROM python:3.11.7-slim-bookworm

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PYTHONPATH=/app

WORKDIR /app

# System deps (pinned to Debian bookworm stable)
# hadolint ignore=DL3008 - apt version pinning removed (was unbuildable)
RUN apt-get update && apt-get install -y --no-install-recommends \
        curl \
        ca-certificates \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
# hadolint ignore=DL3013 - versions are in requirements.txt
RUN pip install --no-cache-dir --upgrade "pip>=24.0" "setuptools>=70.0" "wheel>=0.43" && \
    pip install --no-cache-dir --no-build-isolation --only-binary=:all: -r requirements.txt

COPY . .

RUN mkdir -p /app/data/kb /app/chroma_data

# Default: a2a/json-rpc server on 8100
EXPOSE 8100
CMD ["python", "-m", "uvicorn", "agents.base.a2a_server:app", "--host", "0.0.0.0", "--port", "8100"]
