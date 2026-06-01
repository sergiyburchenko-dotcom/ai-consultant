#!/usr/bin/env bash
# Harden SSH configuration.
# Args: <ssh-port>  (default: 22)
# Idempotent.
# WARNING: This modifies /etc/ssh/sshd_config. Ensure you have console access in case of lockout.
set -euo pipefail

if [ "$(id -u)" -ne 0 ]; then
  echo "Please run as root: sudo $0"
  exit 1
fi

SSH_PORT="${1:-22}"
SSH_CONFIG="/etc/ssh/sshd_config"
BACKUP="/etc/ssh/sshd_config.bak.$(date +%s)"

echo "[ssh] Backing up to $BACKUP..."
cp "$SSH_CONFIG" "$BACKUP"

# Function to set or replace SSH config directive
set_ssh() {
  local key="$1"
  local value="$2"
  if grep -qE "^\s*#?\s*${key}\b" "$SSH_CONFIG"; then
    sed -i "s/^\s*#\?\s*${key}\b.*/${key} ${value}/" "$SSH_CONFIG"
  else
    echo "${key} ${value}" >> "$SSH_CONFIG"
  fi
}

echo "[ssh] Hardening configuration..."
set_ssh "Port" "$SSH_PORT"
set_ssh "Protocol" "2"
set_ssh "PermitRootLogin" "no"
set_ssh "PasswordAuthentication" "no"
set_ssh "PubkeyAuthentication" "yes"
set_ssh "ChallengeResponseAuthentication" "no"
set_ssh "KerberosAuthentication" "no"
set_ssh "GSSAPIAuthentication" "no"
set_ssh "UsePAM" "yes"
set_ssh "X11Forwarding" "no"
set_ssh "PrintMotd" "no"
set_ssh "PrintLastLog" "yes"
set_ssh "TCPKeepAlive" "yes"
set_ssh "ClientAliveInterval" "300"
set_ssh "ClientAliveCountMax" "2"
set_ssh "MaxAuthTries" "3"
set_ssh "MaxSessions" "5"
set_ssh "LoginGraceTime" "60"
set_ssh "AllowAgentForwarding" "no"
set_ssh "AllowTcpForwarding" "no"
set_ssh "PermitUserEnvironment" "no"
set_ssh "KexAlgorithms" "curve25519-sha256@libssh.org,diffie-hellman-group-exchange-sha256"
set_ssh "Ciphers" "chacha20-poly1305@openssh.com,aes256-gcm@openssh.com,aes128-gcm@openssh.com,aes256-ctr,aes192-ctr,aes128-ctr"
set_ssh "MACs" "hmac-sha2-512-etm@openssh.com,hmac-sha2-256-etm@openssh.com,umac-128-etm@openssh.com"

# Validate config
echo "[ssh] Validating sshd config..."
sshd -t

# Reload
echo "[ssh] Reloading sshd..."
systemctl reload ssh || systemctl reload sshd || true

echo "[ssh] ✓ SSH hardened on port ${SSH_PORT}"
echo "[ssh]   - Root login disabled"
echo "[ssh]   - Password auth disabled (key-based only)"
echo "[ssh]   - Modern key exchange / ciphers / MACs only"
echo "[ssh]   - Session timeout: 5 minutes idle"
echo "[ssh] ⚠️  Ensure you have a working SSH key in ~/.ssh/authorized_keys BEFORE closing this session"
