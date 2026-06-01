"""One-command bootstrap for fresh Ubuntu servers."""
#!/usr/bin/env bash
set -e

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

log() { echo -e "${GREEN}[$(date +%T)]${NC} $*"; }
warn() { echo -e "${YELLOW}[WARN]${NC} $*"; }
err() { echo -e "${RED}[ERROR]${NC} $*"; }

# ============================================
# 1. System check
# ============================================
log "Checking system requirements..."

if [ "$(id -u)" -ne 0 ]; then
  err "Please run as root (sudo $0)"
  exit 1
fi

# Check Ubuntu
if ! grep -q "Ubuntu" /etc/os-release 2>/dev/null; then
  warn "Not Ubuntu — some steps may need adjustment"
fi

# ============================================
# 2. Install Docker
# ============================================
if ! command -v docker &> /dev/null; then
  log "Installing Docker..."
  apt-get update
  apt-get install -y ca-certificates curl gnupg lsb-release
  install -m 0755 -d /etc/apt/keyrings
  curl -fsSL https://download.docker.com/linux/ubuntu/gpg | gpg --dearmor -o /etc/apt/keyrings/docker.gpg
  chmod a+r /etc/apt/keyrings/docker.gpg
  echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu $(lsb_release -cs) stable" | tee /etc/apt/sources.list.d/docker.list > /dev/null
  apt-get update
  apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
  log "Docker installed: $(docker --version)"
else
  log "Docker already installed: $(docker --version)"
fi

# ============================================
# 3. NVIDIA Container Toolkit (for GPU)
# ============================================
if command -v nvidia-smi &> /dev/null; then
  log "NVIDIA GPU detected"
  if ! command -v nvidia-container-toolkit &> /dev/null; then
    log "Installing nvidia-container-toolkit..."
    curl -fsSL https://nvidia.github.io/libnvidia-container/gpgkey | gpg --dearmor -o /usr/share/keyrings/nvidia-container-toolkit-keyring.gpg
    curl -s -L https://nvidia.github.io/libnvidia-container/stable/deb/nvidia-container-toolkit.list | sed 's#deb https://#deb [signed-by=/usr/share/keyrings/nvidia-container-toolkit-keyring.gpg] https://#g' | tee /etc/apt/sources.list.d/nvidia-container-toolkit.list
    apt-get update
    apt-get install -y nvidia-container-toolkit
    nvidia-ctk runtime configure --runtime=docker
    systemctl restart docker
    log "nvidia-container-toolkit installed"
  else
    log "nvidia-container-toolkit already installed"
  fi
else
  warn "No NVIDIA GPU detected — avatar/LLM will run on CPU (slow)"
fi

# ============================================
# 4. Clone repo
# ============================================
if [ ! -d /opt/ai-consultant ]; then
  log "Cloning repository..."
  mkdir -p /opt
  cd /opt
  git clone https://github.com/sergiyburchenko-dotcom/ai-consultant.git ai-consultant
  cd ai-consultant
else
  log "Repo already exists at /opt/ai-consultant"
  cd /opt/ai-consultant
  git pull || true
fi

# ============================================
# 5. Environment
# ============================================
if [ ! -f .env ]; then
  log "Creating .env from template..."
  cp .env.example .env
  # Generate random passwords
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
  log "Generated random secrets in .env"
fi

# ============================================
# 6. Build and start
# ============================================
log "Building Docker images..."
docker compose build

log "Starting services..."
docker compose up -d

# ============================================
# 7. Wait for health
# ============================================
log "Waiting for services to be healthy..."
for i in {1..60}; do
  healthy=0
  total=0
  for port in 8000 8001 8002 8003 8004; do
    total=$((total + 1))
    if curl -s -f "http://localhost:${port}/health" > /dev/null 2>&1; then
      healthy=$((healthy + 1))
    fi
  done
  if [ "$healthy" -eq "$total" ]; then
    log "All services healthy!"
    break
  fi
  echo -n "."
  sleep 5
done

# ============================================
# 8. Pull LLM model
# ============================================
log "Pulling Llama 3.1 8B model (4.9GB, may take a while)..."
docker compose exec -T ollama ollama pull llama3.1:8b-instruct-q5_K_M || warn "Model pull failed — run manually later"
log "Pulling BGE-M3 embedding model (2.3GB)..."
docker compose exec -T ollama ollama pull bge-m3 || warn "Embedding model pull failed — run manually later"

# ============================================
# 9. Done
# ============================================
echo ""
log "=========================================="
log "Installation complete!"
log "=========================================="
echo ""
SERVER_IP=$(hostname -I | awk '{print $1}')
echo "  Server IP:    $SERVER_IP"
echo "  Frontend:     http://${SERVER_IP}:3000"
echo "  Backend API:  http://${SERVER_IP}:8000/docs"
echo "  Orchestrator: http://${SERVER_IP}:8000/.well-known/agent.json"
echo "  Grafana:      http://${SERVER_IP}:3001 (admin / see .env GRAFANA_PASSWORD)"
echo ""
log "Run 'make help' to see available commands"
log "Run 'docker compose logs -f' to watch logs"
