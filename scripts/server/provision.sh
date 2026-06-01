#!/usr/bin/env bash
# Server provisioning orchestrator.
# Runs all setup scripts in the correct order.
# Idempotent: safe to re-run.
#
# Usage:
#   sudo ./scripts/server/provision.sh                # full provisioning
#   sudo ./scripts/server/provision.sh --skip-ssl     # skip SSL setup
#   sudo ./scripts/server/provision.sh --no-models    # skip LLM model pull
#
# Environment variables (optional):
#   DOMAIN              - e.g. consultant.example.com (required for SSL)
#   ADMIN_EMAIL         - e.g. admin@example.com (for Let's Encrypt)
#   REPO_URL            - git URL (default: github.com/sergiyburchenko-dotcom/ai-consultant)
#   SSH_PORT            - custom SSH port (default: 22)
#   DISABLE_ROOT_SSH    - set to "true" to disable root SSH login
#   INSTALL_SWAP_GB     - swap size in GB (default: 8)

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
BLUE='\033[0;34m'
NC='\033[0m'

log()  { echo -e "${GREEN}[$(date +%T)]${NC} $*"; }
info() { echo -e "${BLUE}[$(date +%T)]${NC} $*"; }
warn() { echo -e "${YELLOW}[WARN]${NC} $*"; }
err()  { echo -e "${RED}[ERROR]${NC} $*"; }

# Check root
if [ "$(id -u)" -ne 0 ]; then
  err "Please run as root: sudo $0 $*"
  exit 1
fi

SKIP_SSL=0
SKIP_MODELS=0
SKIP_MONITORING=0
SKIP_BACKUP=0
for arg in "$@"; do
  case "$arg" in
    --skip-ssl)        SKIP_SSL=1 ;;
    --no-models)       SKIP_MODELS=1 ;;
    --skip-monitoring) SKIP_MONITORING=1 ;;
    --skip-backup)     SKIP_BACKUP=1 ;;
    -h|--help)
      sed -n '2,18p' "$0" | sed 's/^# //; s/^#//'
      exit 0
      ;;
    *) warn "Unknown arg: $arg" ;;
  esac
done

log "=========================================="
log "  AI Consultant — Server Provisioning"
log "=========================================="
echo ""

# System info
info "System: $(. /etc/os-release && echo "$PRETTY_NAME")"
info "Kernel: $(uname -r)"
info "CPU: $(nproc) cores, $(grep MemTotal /proc/meminfo | awk '{print $2/1024/1024}') GB RAM"
if command -v nvidia-smi &>/dev/null; then
  info "GPU: $(nvidia-smi --query-gpu=name,memory.total --format=csv,noheader)"
else
  warn "No NVIDIA GPU detected — avatar/LLM will run on CPU"
fi
echo ""

# ============================================
# Step 1: Base packages
# ============================================
log "[1/10] Installing base packages..."
"$SCRIPT_DIR/install-base.sh"

# ============================================
# Step 2: Swap
# ============================================
log "[2/10] Configuring swap..."
SWAP_GB="${INSTALL_SWAP_GB:-8}"
"$SCRIPT_DIR/setup-swap.sh" "$SWAP_GB"

# ============================================
# Step 3: SSH hardening
# ============================================
log "[3/10] Hardening SSH..."
SSH_PORT="${SSH_PORT:-22}"
"$SCRIPT_DIR/harden-ssh.sh" "$SSH_PORT"

# ============================================
# Step 4: Firewall
# ============================================
log "[4/10] Configuring firewall (ufw)..."
"$SCRIPT_DIR/setup-ufw.sh" "$SSH_PORT"

# ============================================
# Step 5: Fail2ban
# ============================================
log "[5/10] Installing fail2ban..."
"$SCRIPT_DIR/setup-fail2ban.sh" "$SSH_PORT"

# ============================================
# Step 6: Auto-updates
# ============================================
log "[6/10] Configuring unattended-upgrades..."
"$SCRIPT_DIR/setup-auto-updates.sh"

# ============================================
# Step 7: Docker + NVIDIA
# ============================================
log "[7/10] Installing Docker + NVIDIA runtime..."
"$SCRIPT_DIR/install-docker.sh"

# ============================================
# Step 8: Deploy key + clone repo
# ============================================
log "[8/10] Cloning repository..."
REPO_URL="${REPO_URL:-https://github.com/sergiyburchenko-dotcom/ai-consultant.git}"
"$SCRIPT_DIR/clone-repo.sh" "$REPO_URL"

# ============================================
# Step 9: SSL
# ============================================
if [ "$SKIP_SSL" -eq 0 ] && [ -n "${DOMAIN:-}" ]; then
  log "[9/10] Setting up SSL (Let's Encrypt)..."
  ADMIN_EMAIL="${ADMIN_EMAIL:-admin@${DOMAIN}}"
  "$SCRIPT_DIR/setup-ssl.sh" "$DOMAIN" "$ADMIN_EMAIL"
else
  info "[9/10] Skipping SSL (use --skip-ssl=0 with DOMAIN set, or run setup-ssl.sh later)"
fi

# ============================================
# Step 10: Monitoring + backup + final deploy
# ============================================
log "[10/10] Final setup..."
if [ "$SKIP_MONITORING" -eq 0 ]; then
  "$SCRIPT_DIR/setup-monitoring.sh"
fi
if [ "$SKIP_BACKUP" -eq 0 ]; then
  "$SCRIPT_DIR/setup-backup-cron.sh"
fi
"$SCRIPT_DIR/deploy.sh" ${SKIP_MODELS:+--no-models}

# ============================================
# Summary
# ============================================
echo ""
log "=========================================="
log "  Provisioning complete!"
log "=========================================="
echo ""
SERVER_IP=$(hostname -I | awk '{print $1}')
echo "  Server IP:  $SERVER_IP"
echo "  SSH port:  ${SSH_PORT}"
if [ -n "${DOMAIN:-}" ]; then
  echo "  Domain:    https://${DOMAIN}"
  echo "  Frontend:  https://${DOMAIN}"
  echo "  API docs:  https://${DOMAIN}/api/v1/docs"
fi
echo ""
echo "  Local URLs (if no domain):"
echo "    Frontend:  http://${SERVER_IP}:3000"
echo "    Backend:   http://${SERVER_IP}:8000/docs"
echo "    Grafana:   http://${SERVER_IP}:3001 (admin / GRAFANA_PASSWORD)"
echo ""
log "Next steps:"
echo "  1. SSH in: ssh -p ${SSH_PORT} $(whoami)@${SERVER_IP}"
echo "  2. Check status: cd /opt/ai-consultant && make status"
echo "  3. View logs: make logs"
echo "  4. Configure alerts in Grafana"
