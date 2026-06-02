# A2A agents-service - generic base image
# Used by: deploy.yml matrix for agents-service (provides a CI-buildable base)
# The specialist agents and orchestrator use their own Dockerfiles:
#   - Dockerfile.agent (with AGENT_NAME build arg) for faq, admission, etc.
#   - Dockerfile.orchestrator for the orchestrator
FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PYTHONPATH=/app

WORKDIR /app

# System deps (curl for healthcheck)
RUN apt-get update && apt-get install -y --no-install-recommends \
        curl ca-certificates \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN mkdir -p /app/data/kb /app/chroma_data

# Default: a2a/json-rpc server on 8100
EXPOSE 8100
CMD ["python", "-m", "uvicorn", "agents.base.a2a_server:app", "--host", "0.0.0.0", "--port", "8100"]
