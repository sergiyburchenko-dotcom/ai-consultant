#!/usr/bin/env bash
# Setup systemd units for Telegram bot + daily report
# Requires: setup-telegram.sh already ran
#
# Usage: sudo bash scripts/server/setup-telegram-bot.sh

set -uo pipefail

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

if [ "$(id -u)" -ne 0 ]; then
  echo -e "${RED}Must run as root. Use: sudo $0${NC}"
  exit 1
fi

CREDS_FILE="/etc/ai-consultant/telegram.env"
PROJECT_DIR="${PROJECT_DIR:-/opt/ai-consultant}"
SCRIPT_DIR="$PROJECT_DIR/scripts/server"

if [ ! -f "$CREDS_FILE" ]; then
  echo -e "${RED}Telegram not configured. Run: sudo make notify-setup${NC}"
  exit 1
fi

if [ ! -f "$SCRIPT_DIR/telegram-bot.sh" ]; then
  echo -e "${RED}telegram-bot.sh not found at $SCRIPT_DIR${NC}"
  exit 1
fi

# ============================================
# Bot service (long-running daemon)
# ============================================
echo -e "${YELLOW}==> Creating /etc/systemd/system/ai-consultant-bot.service${NC}"

cat > /etc/systemd/system/ai-consultant-bot.service <<EOF
[Unit]
Description=AI Consultant Telegram Bot
After=network-online.target docker.service
Wants=network-online.target
Requires=docker.service

[Service]
Type=simple
EnvironmentFile=${CREDS_FILE}
Environment=PROJECT_DIR=${PROJECT_DIR}
ExecStart=/bin/bash ${SCRIPT_DIR}/telegram-bot.sh
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal
SyslogIdentifier=ai-consultant-bot

# Security hardening
NoNewPrivileges=false
ProtectSystem=full
ProtectHome=true
ReadWritePaths=/tmp /var/lib/ai-consultant

[Install]
WantedBy=multi-user.target
EOF

# ============================================
# Daily report service
# ============================================
echo -e "${YELLOW}==> Creating /etc/systemd/system/ai-consultant-daily-report.{service,timer}${NC}"

cat > /etc/systemd/system/ai-consultant-daily-report.service <<EOF
[Unit]
Description=AI Consultant Daily Status Report
After=docker.service
Requires=docker.service

[Service]
Type=oneshot
EnvironmentFile=${CREDS_FILE}
Environment=PROJECT_DIR=${PROJECT_DIR}
ExecStart=/bin/bash ${SCRIPT_DIR}/daily-report.sh
StandardOutput=journal
StandardError=journal
SyslogIdentifier=ai-consultant-daily
EOF

cat > /etc/systemd/system/ai-consultant-daily-report.timer <<EOF
[Unit]
Description=Send AI Consultant daily report at 09:00 (Kyiv time)
Requires=ai-consultant-daily-report.service

[Timer]
# 09:00 Kyiv time (EEST = UTC+3, so 06:00 UTC in summer / 07:00 UTC in winter)
# Using 06:00 UTC for Kyiv summer time
OnCalendar=*-*-* 06:00:00 UTC
Persistent=true
RandomizedDelaySec=5min

[Install]
WantedBy=timers.target
EOF

# ============================================
# Enable and start
# ============================================
systemctl daemon-reload
systemctl enable ai-consultant-bot.service
systemctl enable ai-consultant-daily-report.timer
systemctl start ai-consultant-bot.service
systemctl start ai-consultant-daily-report.timer

echo ""
echo -e "${GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${GREEN}  ✅ Bot + Daily Report installed${NC}"
echo -e "${GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""
echo "Bot service status:"
systemctl status ai-consultant-bot.service --no-pager | head -5
echo ""
echo "Daily report timer:"
systemctl list-timers ai-consultant-daily-report --no-pager | head -5
echo ""
echo "Test commands (send in Telegram):"
echo "  /start      - Welcome"
echo "  /help       - All commands"
echo "  /status     - Quick health check"
echo "  /services   - Per-service status"
echo "  /metrics    - GPU/Disk/Memory"
echo "  /logs avatar-service   - Last 50 log lines"
echo "  /restart avatar-service - Restart (with confirm)"
echo ""
echo "Test daily report now:"
echo "  sudo systemctl start ai-consultant-daily-report.service"
echo ""
echo "View logs:"
echo "  sudo journalctl -u ai-consultant-bot -f"
echo "  sudo journalctl -u ai-consultant-daily-report -f"
echo ""
echo "Disable:"
echo "  sudo systemctl disable --now ai-consultant-bot.service"
echo "  sudo systemctl disable --now ai-consultant-daily-report.timer"
