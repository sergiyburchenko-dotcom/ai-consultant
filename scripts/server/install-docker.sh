#!/usr/bin/env bash
# Install Docker Engine + NVIDIA Container Toolkit.
# Idempotent.
set -euo pipefail

if [ "$(id -u)" -ne 0 ]; then
  echo "Please run as root: sudo $0"
  exit 1
fi

export DEBIAN_FRONTEND=noninteractive

# ============================================
# Docker
# ============================================
if ! command -v docker &> /dev/null; then
  echo "[docker] Installing Docker Engine..."

  # Remove old versions
  apt-get remove -y docker docker-engine docker.io containerd runc 2>/dev/null || true

  # Add Docker repo
  install -m 0755 -d /etc/apt/keyrings
  curl -fsSL https://download.docker.com/linux/ubuntu/gpg | gpg --dearmor -o /etc/apt/keyrings/docker.gpg
  chmod a+r /etc/apt/keyrings/docker.gpg
  echo \
    "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu \
    $(. /etc/os-release && echo "$VERSION_CODENAME") stable" | \
    tee /etc/apt/sources.list.d/docker.list > /dev/null
  apt-get update

  apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin

  # Configure Docker daemon
  mkdir -p /etc/docker
  cat > /etc/docker/daemon.json <<'EOF'
{
  "log-driver": "json-file",
  "log-opts": {
    "max-size": "10m",
    "max-file": "3"
  },
  "default-ulimits": {
    "nofile": {
      "Name": "nofile",
      "Hard": 65536,
      "Soft": 65536
    }
  },
  "storage-driver": "overlay2"
}
EOF

  systemctl restart docker
  echo "[docker] ✓ Docker installed: $(docker --version)"
else
  echo "[docker] ✓ Docker already installed: $(docker --version)"
fi

# ============================================
# Docker Compose
# ============================================
if ! docker compose version &> /dev/null; then
  echo "[compose] Installing docker-compose-plugin..."
  apt-get install -y docker-compose-plugin
fi
echo "[compose] ✓ $(docker compose version)"

# ============================================
# NVIDIA Container Toolkit
# ============================================
if command -v nvidia-smi &> /dev/null; then
  if ! command -v nvidia-container-toolkit &> /dev/null; then
    echo "[nvidia] Installing nvidia-container-toolkit..."

    curl -fsSL https://nvidia.github.io/libnvidia-container/gpgkey | \
      gpg --dearmor -o /usr/share/keyrings/nvidia-container-toolkit-keyring.gpg

    curl -s -L https://nvidia.github.io/libnvidia-container/stable/deb/nvidia-container-toolkit.list | \
      sed 's#deb https://#deb [signed-by=/usr/share/keyrings/nvidia-container-toolkit-keyring.gpg] https://#g' | \
      tee /etc/apt/sources.list.d/nvidia-container-toolkit.list

    apt-get update
    apt-get install -y nvidia-container-toolkit

    nvidia-ctk runtime configure --runtime=docker
    systemctl restart docker
    echo "[nvidia] ✓ nvidia-container-toolkit installed"
  else
    echo "[nvidia] ✓ nvidia-container-toolkit already installed"
  fi

  # Test GPU in Docker
  echo "[nvidia] Testing GPU access in Docker..."
  if docker run --rm --runtime=nvidia --gpus all nvidia/cuda:12.0.0-base-ubuntu22.04 nvidia-smi 2>&1 | head -5; then
    echo "[nvidia] ✓ GPU accessible from Docker"
  else
    echo "[nvidia] ⚠️  GPU test failed — check NVIDIA driver installation"
  fi
else
  echo "[nvidia] ⚠️  No NVIDIA GPU detected — services will run on CPU"
fi

# ============================================
# User permissions
# ============================================
TARGET_USER="${SUDO_USER:-ubuntu}"
if id "$TARGET_USER" &>/dev/null; then
  echo "[docker] Adding $TARGET_USER to docker group..."
  usermod -aG docker "$TARGET_USER"
  echo "[docker] ⚠️  $TARGET_USER needs to log out and back in for group changes to take effect"
fi
