#!/usr/bin/env bash
# Install NVIDIA drivers + nvidia-container-runtime for AI Consultant
# Supports: Turing (RTX 20xx), Ampere (RTX 30xx), Ada (RTX 40xx), Hopper (H100)
# Tested on: Ubuntu 22.04, 24.04
#
# Usage: sudo bash scripts/server/install-nvidia.sh
# Or with driver version: sudo bash scripts/server/install-nvidia.sh 535
#
# After install: REBOOT REQUIRED

set -uo pipefail

DRIVER_VERSION="${1:-535}"
NVIDIA_GPG_KEY_URL="https://nvidia.github.io/libnvidia-container/gpgkey"
NVIDIA_REPO_URL="https://nvidia.github.io/libnvidia-container/stable/deb/nvidia-container-toolkit.list"

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

log()  { echo -e "${GREEN}==>${NC} $*"; }
warn() { echo -e "${YELLOW}==>${NC} $*"; }
err()  { echo -e "${RED}==>${NC} $*"; }

# ============================================
# Pre-checks
# ============================================
if [ "$(id -u)" -ne 0 ]; then
  err "Must run as root. Use: sudo $0"
  exit 1
fi

if ! command -v lspci &>/dev/null; then
  apt-get install -y pciutils
fi

# Detect GPU
log "Detecting NVIDIA GPU..."
GPU_INFO=$(lspci | grep -i nvidia | grep -i "VGA\|3D" | head -1)
if [ -z "$GPU_INFO" ]; then
  err "No NVIDIA GPU detected. Aborting."
  exit 1
fi
echo "  Detected: $GPU_INFO"

# Detect architecture
ARCH=$(dpkg --print-architecture)
log "Architecture: $ARCH"

# ============================================
# Install driver
# ============================================
log "Installing nvidia-driver-${DRIVER_VERSION}..."

apt-get update
apt-get install -y \
  "nvidia-driver-${DRIVER_VERSION}" \
  "nvidia-utils-${DRIVER_VERSION}" \
  nvidia-cuda-toolkit

# ============================================
# Install nvidia-container-runtime
# ============================================
log "Installing nvidia-container-runtime..."

# Add NVIDIA GPG key
curl -fsSL "$NVIDIA_GPG_KEY_URL" | \
  gpg --dearmor -o /usr/share/keyrings/nvidia-container-toolkit-keyring.gpg

# Add repository
curl -s -L "$NVIDIA_REPO_URL" | \
  sed 's#deb https://#deb [signed-by=/usr/share/keyrings/nvidia-container-toolkit-keyring.gpg] https://#g' | \
  tee /etc/apt/sources.list.d/nvidia-container-toolkit.list

apt-get update
apt-get install -y nvidia-container-toolkit

# ============================================
# Configure Docker
# ============================================
if command -v docker &>/dev/null; then
  log "Configuring Docker to use nvidia runtime..."
  nvidia-ctk runtime configure --runtime=docker
  systemctl restart docker
  log "Docker reconfigured"
else
  warn "Docker not installed. Will need to run 'nvidia-ctk runtime configure --runtime=docker' after installing Docker."
fi

# ============================================
# Summary
# ============================================
echo ""
log "==========================================="
log "  NVIDIA driver + container-toolkit installed"
log "==========================================="
echo ""
echo "Driver:     nvidia-driver-${DRIVER_VERSION}"
echo "GPU:        $GPU_INFO"
echo ""
warn "REBOOT REQUIRED to load kernel modules:"
echo "  sudo reboot"
echo ""
echo "After reboot, verify with:"
echo "  nvidia-smi"
echo ""
echo "Test Docker GPU passthrough:"
echo "  docker run --rm --gpus all nvidia/cuda:12.2.0-base-ubuntu22.04 nvidia-smi"
echo ""
echo "If you have 11GB VRAM (RTX 2080 Ti), use the override:"
echo "  docker compose -f docker-compose.yml -f docker-compose.gpu-11gb.yml up -d"
echo ""

exit 0
