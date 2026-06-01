#!/usr/bin/env bash
# Deploy AI Consultant application: env, build, up, wait healthy, pull model.
# Runs in /opt/ai-consultant.
# Args:
#   --no-models   Skip LLM model pull
#   --rebuild     Force rebuild of all images
set -euo pipefail

INSTALL_DIR="/opt/ai-consultant"
TARGET_USER="${SUDO_USER:-ubuntu}"

cd "$INSTALL_DIR"

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'
log()  { echo -e "${GREEN}[$(date +%T)]${NC} $*"; }
warn() { echo -e "${YELLOW}[WARN]${NC} $*"; }

PULL_MODELS=1
REBUILD=0
for arg in "$@"; do
  case "$arg" in
    --no-models) PULL_MODELS=0 ;;
    --rebuild)   REBUILD=1 ;;
  esac
done

# ============================================
# 1. Environment
# ============================================
if [ ! -f .env ]; then
  log "Creating .env from template..."
  cp .env.example .env
  POSTGRES_PASS=$(openssl rand -hex 16)
  JWT_SECRET=$(openssl rand -hex 32)
  GRAFANA_PASS=$(openssl rand -hex 12)
  REDIS_PASS=$(openssl rand -hex 16)
  INTERNAL_TOKEN=$(openssl rand -hex 32)
  sed -i "s|CHANGE_ME_POSTGRES|${POSTGRES_PASS}|g" .env
  sed -i "s|CHANGE_ME_JWT|${JWT_SECRET}|g" .env
  sed -i "s|CHANGE_ME_GRAFANA|${GRAFANA_PASS}|g" .env
  sed -i "s|CHANGE_ME_REDIS|${REDIS_PASS}|g" .env
  sed -i "s|CHANGE_ME_INTERNAL|${INTERNAL_TOKEN}|g" .env
  chown "$TARGET_USER:$TARGET_USER" .env
  chmod 600 .env
  log "✓ .env created with random secrets"
else
  log "✓ .env exists"
fi

# Ensure data dirs exist with correct ownership
mkdir -p data/{postgres,redis,chroma,ollama,avatars,logs,backups,prometheus,grafana}
chown -R "$TARGET_USER:$TARGET_USER" data
chmod 755 data

# ============================================
# 2. Pull latest code
# ============================================
log "Pulling latest code..."
sudo -u "$TARGET_USER" git pull --rebase --autostash 2>/dev/null || {
  warn "Pull failed, using local"
}

# ============================================
# 3. Build
# ============================================
if [ "$REBUILD" -eq 1 ]; then
  log "Building all images (rebuild)..."
  sudo -u "$TARGET_USER" docker compose build --no-cache
else
  log "Building images (incremental)..."
  sudo -u "$TARGET_USER" docker compose build
fi

# ============================================
# 4. Start
# ============================================
log "Starting services..."
sudo -u "$TARGET_USER" docker compose up -d

# ============================================
# 5. Wait for health
# ============================================
log "Waiting for services to be healthy..."
HEALTH_PORTS=(8000 8001 8002 8003 8004 3000)
for attempt in {1..60}; do
  healthy=0
  for port in "${HEALTH_PORTS[@]}"; do
    if curl -s -f "http://localhost:${port}/health" > /dev/null 2>&1; then
      healthy=$((healthy + 1))
    fi
  done
  if [ "$healthy" -eq "${#HEALTH_PORTS[@]}" ]; then
    log "✓ All ${#HEALTH_PORTS[@]} services healthy"
    break
  fi
  echo -n "."
  sleep 5
done

# ============================================
# 6. Pull LLM models
# ============================================
if [ "$PULL_MODELS" -eq 1 ]; then
  log "Pulling LLM models (this may take a while)..."
  log "  → llama3.1:8b-instruct-q5_K_M (~4.9GB)"
  sudo -u "$TARGET_USER" docker compose exec -T ollama ollama pull llama3.1:8b-instruct-q5_K_M || warn "Failed to pull main model"
  log "  → bge-m3 (~2.3GB)"
  sudo -u "$TARGET_USER" docker compose exec -T ollama ollama pull bge-m3 || warn "Failed to pull embedding model"
fi

# ============================================
# 7. Summary
# ============================================
echo ""
log "=========================================="
log "  Deployment complete"
log "=========================================="
sudo -u "$TARGET_USER" docker compose ps
