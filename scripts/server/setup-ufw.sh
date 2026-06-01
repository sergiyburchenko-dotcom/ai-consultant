#!/usr/bin/env bash
# Configure UFW firewall.
# Args: <ssh-port>  (default: 22)
# Idempotent.
set -euo pipefail

if [ "$(id -u)" -ne 0 ]; then
  echo "Please run as root: sudo $0"
  exit 1
fi

SSH_PORT="${1:-22}"

echo "[ufw] Configuring firewall..."

# Reset to defaults
ufw --force reset

# Default policies
ufw default deny incoming
ufw default allow outgoing

# Loopback
ufw allow in on lo
ufw allow out on lo

# SSH
ufw allow "${SSH_PORT}/tcp" comment "SSH"

# Web
ufw allow 80/tcp  comment "HTTP"
ufw allow 443/tcp comment "HTTPS"

# WebRTC media (UDP range used by coturn/mediasoup/avatar-service)
ufw allow 10000:20000/udp comment "WebRTC media"

# Rate limit SSH
ufw limit "${SSH_PORT}/tcp" comment "SSH rate limit"

# Enable
echo "[ufw] Enabling ufw..."
ufw --force enable
ufw status verbose

echo "[ufw] ✓ Firewall configured"
echo "[ufw]   Open: ${SSH_PORT}/tcp (SSH), 80/tcp (HTTP), 443/tcp (HTTPS), 10000-20000/udp (WebRTC)"
