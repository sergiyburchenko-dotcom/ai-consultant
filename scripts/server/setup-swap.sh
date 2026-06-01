#!/usr/bin/env bash
# Create and configure swap file.
# Args: <size-in-gb>  (default: 8)
# Idempotent.
set -euo pipefail

if [ "$(id -u)" -ne 0 ]; then
  echo "Please run as root: sudo $0"
  exit 1
fi

SWAP_GB="${1:-8}"
SWAP_FILE="/swapfile"

echo "[swap] Configuring ${SWAP_GB}GB swap..."

# Check if swap already exists
if swapon --show | grep -q "$SWAP_FILE"; then
  CURRENT_SIZE=$(swapon --show --bytes | awk -v f="$SWAP_FILE" '$1==f {print $3}')
  CURRENT_GB=$((CURRENT_SIZE / 1024 / 1024 / 1024))
  if [ "$CURRENT_GB" -ge "$SWAP_GB" ]; then
    echo "[swap] ✓ Swap already configured: ${CURRENT_GB}GB"
    exit 0
  else
    echo "[swap] Resizing swap from ${CURRENT_GB}GB to ${SWAP_GB}GB..."
    swapoff "$SWAP_FILE"
    rm -f "$SWAP_FILE"
  fi
fi

# Check existing swap on a different file
if [ -f "$SWAP_FILE" ]; then
  echo "[swap] Removing old swap file..."
  swapoff "$SWAP_FILE" 2>/dev/null || true
  rm -f "$SWAP_FILE"
fi

echo "[swap] Creating ${SWAP_GB}GB swap file (this may take a minute)..."
fallocate -l "${SWAP_GB}G" "$SWAP_FILE" || dd if=/dev/zero of="$SWAP_FILE" bs=1M count=$((SWAP_GB * 1024)) status=progress
chmod 600 "$SWAP_FILE"
mkswap "$SWAP_FILE"
swapon "$SWAP_FILE"

# Add to fstab if not present
if ! grep -q "$SWAP_FILE" /etc/fstab; then
  echo "$SWAP_FILE none swap sw 0 0" >> /etc/fstab
fi

# Tune swappiness (lower = less swap usage, better for servers with lots of RAM)
sysctl vm.swappiness=10
if ! grep -q "vm.swappiness" /etc/sysctl.conf; then
  echo "vm.swappiness=10" >> /etc/sysctl.conf
fi

echo "[swap] ✓ Swap configured: ${SWAP_GB}GB at ${SWAP_FILE}"
free -h
