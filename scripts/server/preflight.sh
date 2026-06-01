#!/usr/bin/env bash
# Pre-flight check: verify the server is ready for AI Consultant deployment.
# Run this BEFORE running provision.sh to catch issues early.
#
# Usage: sudo bash scripts/server/preflight.sh
#
# Exits 0 if ready, 1 if any critical issue.

set -uo pipefail

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

PASS=0
WARN=0
FAIL=0

pass() { echo -e "  ${GREEN}✓${NC} $*"; PASS=$((PASS + 1)); }
warn() { echo -e "  ${YELLOW}⚠${NC}  $*"; WARN=$((WARN + 1)); }
fail() { echo -e "  ${RED}✗${NC} $*"; FAIL=$((FAIL + 1)); }
section() { echo ""; echo -e "${GREEN}== $* ==${NC}"; }

# Check root
if [ "$(id -u)" -ne 0 ]; then
  fail "Not running as root. Use: sudo $0"
  exit 1
fi

# Load OS info
. /etc/os-release

section "System"

if [ "$ID" = "ubuntu" ]; then
  pass "OS: $PRETTY_NAME"
else
  fail "Not Ubuntu (got: $ID). This script targets Ubuntu 22.04/24.04"
fi

KERNEL=$(uname -r)
case "$KERNEL" in
  *generic|*cloud|*azure|*aws|*gcp) pass "Kernel: $KERNEL" ;;
  *) warn "Unusual kernel: $KERNEL (may be custom build, not necessarily a problem)" ;;
esac

# CPU
CORES=$(nproc)
if [ "$CORES" -ge 4 ]; then
  pass "CPU: $CORES cores"
else
  warn "CPU: $CORES cores (recommended: 8+)"
fi

# RAM
RAM_GB=$(grep MemTotal /proc/meminfo | awk '{print int($2/1024/1024)}')
if [ "$RAM_GB" -ge 32 ]; then
  pass "RAM: ${RAM_GB}GB (excellent)"
elif [ "$RAM_GB" -ge 16 ]; then
  pass "RAM: ${RAM_GB}GB (good)"
else
  fail "RAM: ${RAM_GB}GB (minimum 16GB recommended)"
fi

# Disk
DISK_GB=$(df -BG / | tail -1 | awk '{print int($4)}')
if [ "$DISK_GB" -ge 100 ]; then
  pass "Disk free: ${DISK_GB}GB"
elif [ "$DISK_GB" -ge 50 ]; then
  warn "Disk free: ${DISK_GB}GB (need 50GB+ for Docker images + LLM models)"
else
  fail "Disk free: ${DISK_GB}GB (need 50GB+ for Docker images + LLM models)"
fi

section "Network"

# Internet check
if curl -s -f -o /dev/null --max-time 5 https://github.com; then
  pass "Internet: GitHub reachable"
else
  fail "Internet: GitHub unreachable. Check DNS and firewall."
fi

# DNS
if getent hosts github.com > /dev/null 2>&1; then
  pass "DNS: github.com resolves"
else
  fail "DNS: cannot resolve github.com"
fi

# IP detection
PUBLIC_IP=$(curl -s --max-time 5 ifconfig.me 2>/dev/null || echo "unknown")
echo "  → Public IP: $PUBLIC_IP"

section "GPU"

if command -v nvidia-smi &>/dev/null; then
  pass "nvidia-smi: installed"
  nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader | sed 's/^/    /'
  GPU_MEM=$(nvidia-smi --query-gpu=memory.total --format=csv,noheader,nounits | head -1)
  if [ "$GPU_MEM" -ge 12000 ]; then
    pass "GPU memory: ${GPU_MEM}MB (sufficient for Llama 3.1 8B + LivePortrait)"
  elif [ "$GPU_MEM" -ge 8000 ]; then
    warn "GPU memory: ${GPU_MEM}MB (will work but may need smaller models)"
  else
    warn "GPU memory: ${GPU_MEM}MB (limited — may need CPU fallback for some services)"
  fi
else
  warn "nvidia-smi: not installed (services will run on CPU only)"
fi

section "Existing state"

# Check if Docker already installed
if command -v docker &> /dev/null; then
  pass "Docker: $(docker --version)"
  if docker info 2>/dev/null | grep -q "Server Version"; then
    pass "Docker daemon: running"
  else
    warn "Docker daemon: not running (will be started by install)"
  fi
else
  echo "  → Docker: not installed (will be installed)"
fi

# Check if /opt/ai-consultant exists
if [ -d /opt/ai-consultant/.git ]; then
  warn "/opt/ai-consultant: already exists (will pull latest)"
  cd /opt/ai-consultant
  CURRENT_COMMIT=$(git log --oneline -1 2>/dev/null | head -c 60)
  echo "    Current: $CURRENT_COMMIT"
else
  echo "  → /opt/ai-consultant: not present (will be cloned)"
fi

# Check if anything is listening on our ports
echo ""
section "Port availability"
for port in 22 80 443 3000 3001 5432 8000 8001 8002 8003 8004 8005 8006 9090 9100; do
  if ss -tln 2>/dev/null | grep -q ":$port "; then
    PROCESS=$(ss -tlnp 2>/dev/null | grep ":$port " | head -1 | awk '{print $NF}' | grep -oP 'pid=\K[0-9]+' | head -1)
    if [ -n "$PROCESS" ]; then
      PROCESS_NAME=$(cat /proc/$PROCESS/comm 2>/dev/null || echo "unknown")
      if [ "$port" = "22" ]; then
        pass "Port $port: in use by $PROCESS_NAME (expected — SSH)"
      else
        warn "Port $port: in use by $PROCESS_NAME (will be stopped if it's Docker)"
      fi
    fi
  fi
done

section "Required ports (need to be FREE before provisioning)"
for port in 80 443 3000 8000; do
  if ! ss -tln 2>/dev/null | grep -q ":$port "; then
    pass "Port $port: free"
  else
    fail "Port $port: occupied (stop the service or change docker-compose ports)"
  fi
done

section "SSH"

# Check if we have a non-root user
if [ -n "${SUDO_USER:-}" ]; then
  TARGET_USER="$SUDO_USER"
  pass "Sudo user: $TARGET_USER"
elif id ubuntu &>/dev/null; then
  TARGET_USER="ubuntu"
  pass "Default user: ubuntu"
elif id admin &>/dev/null; then
  TARGET_USER="admin"
  pass "Default user: admin"
else
  warn "No common admin user found. You may need to add one before SSH hardening."
fi

# Check SSH keys
if [ -n "${TARGET_USER:-}" ] && [ -d "/home/$TARGET_USER/.ssh" ]; then
  AUTH_KEYS="/home/$TARGET_USER/.ssh/authorized_keys"
  if [ -f "$AUTH_KEYS" ] && [ -s "$AUTH_KEYS" ]; then
    KEY_COUNT=$(grep -c "ssh-" "$AUTH_KEYS" 2>/dev/null || echo 0)
    if [ "$KEY_COUNT" -gt 0 ]; then
      pass "SSH keys: $KEY_COUNT installed for $TARGET_USER"
    else
      fail "SSH keys: authorized_keys exists but empty. SSH hardening will lock you out!"
    fi
  else
    fail "SSH keys: no authorized_keys for $TARGET_USER. SSH hardening will lock you out!"
  fi
else
  warn "No /home/$TARGET_USER/.ssh directory (root login only or password-only auth)"
fi

# Check current SSH config
SSHD_CFG="/etc/ssh/sshd_config"
if grep -qE "^\s*PasswordAuthentication\s+yes" "$SSHD_CFG" 2>/dev/null; then
  warn "Current SSH: PasswordAuthentication is yes (will be disabled by hardening)"
fi

section "Domain (for SSL)"

if [ -n "${DOMAIN:-}" ]; then
  DOMAIN_IP=$(getent hosts "$DOMAIN" 2>/dev/null | awk '{print $1}' | head -1)
  if [ -n "$DOMAIN_IP" ]; then
    if [ "$DOMAIN_IP" = "$PUBLIC_IP" ]; then
      pass "Domain $DOMAIN → $DOMAIN_IP matches server IP"
    else
      warn "Domain $DOMAIN → $DOMAIN_IP does NOT match server IP ($PUBLIC_IP). Update DNS A record first."
    fi
  else
    fail "Domain $DOMAIN does not resolve. Set up DNS A record first."
  fi
else
  echo "  → DOMAIN env var not set (SSL setup will be skipped)"
  echo "    To enable SSL: export DOMAIN=consultant.example.com"
fi

# ============================================
# Summary
# ============================================
echo ""
echo "=========================================="
echo -e "  ${GREEN}Pass: $PASS${NC}  ${YELLOW}Warn: $WARN${NC}  ${RED}Fail: $FAIL${NC}"
echo "=========================================="
echo ""

if [ "$FAIL" -gt 0 ]; then
  echo -e "${RED}✗ Critical issues found.${NC} Fix them before running provision.sh:"
  echo "  - Install missing dependencies (apt update && apt install -y ...)"
  echo "  - Add SSH keys before SSH hardening"
  echo "  - Free up occupied ports"
  echo "  - Configure DNS for SSL"
  exit 1
fi

if [ "$WARN" -gt 0 ]; then
  echo -e "${YELLOW}⚠ Warnings found.${NC} Review above. Provisioning can proceed but may need adjustments."
fi

echo -e "${GREEN}✓ Ready to provision.${NC}"
echo ""
echo "Next step:"
echo "  sudo bash scripts/server/provision.sh"
if [ -n "${DOMAIN:-}" ]; then
  echo "  sudo bash scripts/server/setup-ssl.sh $DOMAIN admin@$DOMAIN"
fi
