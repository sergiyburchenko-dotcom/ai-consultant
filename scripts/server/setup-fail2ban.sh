#!/usr/bin/env bash
# Install and configure fail2ban.
# Args: <ssh-port>  (default: 22)
# Idempotent.
set -euo pipefail

if [ "$(id -u)" -ne 0 ]; then
  echo "Please run as root: sudo $0"
  exit 1
fi

SSH_PORT="${1:-22}"

echo "[fail2ban] Installing/configuring..."

# Install (if not already from base)
if ! command -v fail2ban-client &> /dev/null; then
  apt-get install -y fail2ban
fi

# Create custom config
F2B_LOCAL="/etc/fail2ban/jail.local"
cat > "$F2B_LOCAL" <<EOF
# AI Consultant fail2ban configuration
[DEFAULT]
bantime  = 1h
findtime = 10m
maxretry = 5
backend  = systemd

[sshd]
enabled = true
port    = ${SSH_PORT}
filter  = sshd
logpath = %(sshd_log)s
maxretry = 3
bantime  = 24h

[nginx-http-auth]
enabled = true
port    = http,https
filter  = nginx-http-auth
logpath = /var/log/nginx/error.log
maxretry = 5

[nginx-badbots]
enabled = true
port    = http,https
filter  = nginx-badbots
logpath = /var/log/nginx/access.log
maxretry = 2
bantime  = 48h

[nginx-noscript]
enabled = true
port    = http,https
filter  = nginx-noscript
logpath = /var/log/nginx/access.log
maxretry = 3

[nginx-ddos]
enabled = true
port    = http,https
filter  = nginx-ddos
logpath = /var/log/nginx/access.log
maxretry = 200
findtime = 60
bantime  = 1h
EOF

# Restart
systemctl enable fail2ban
systemctl restart fail2ban

# Status
echo "[fail2ban] ✓ Configured"
fail2ban-client status
fail2ban-client status sshd
