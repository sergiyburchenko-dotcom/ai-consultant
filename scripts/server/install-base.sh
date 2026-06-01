#!/usr/bin/env bash
# Install base packages required for AI Consultant.
# Idempotent: safe to re-run.
set -euo pipefail

if [ "$(id -u)" -ne 0 ]; then
  echo "Please run as root: sudo $0"
  exit 1
fi

export DEBIAN_FRONTEND=noninteractive

echo "[base] Updating apt cache..."
apt-get update

echo "[base] Installing base packages..."
PACKAGES=(
  # Core
  curl
  wget
  git
  ca-certificates
  gnupg
  lsb-release
  apt-transport-https
  software-properties-common
  # System tools
  htop
  iotop
  iftop
  net-tools
  vim
  nano
  tmux
  unzip
  zip
  jq
  tree
  rsync
  cron
  # Security
  ufw
  fail2ban
  unattended-upgrades
  apt-listchanges
  # SSL
  certbot
  python3-certbot-nginx
  # Build tools (for some Python wheels)
  build-essential
  python3-dev
  python3-pip
  python3-venv
  # Monitoring
  prometheus-node-exporter
  # Misc
  sysstat
  dstat
  glances
)

apt-get install -y --no-install-recommends "${PACKAGES[@]}"

echo "[base] ✓ Base packages installed"
