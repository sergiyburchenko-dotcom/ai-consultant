#!/usr/bin/env bash
# Setup systemd health monitor for AI Consultant
# Sends Telegram notification when a service becomes unhealthy
#
# Runs every 5 minutes via systemd timer.
#
# Usage: sudo bash scripts/server/setup-telegram-monitor.sh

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

if [ ! -f "$CREDS_FILE" ]; then
  echo -e "${RED}Telegram not configured. Run setup-telegram.sh first.${NC}"
  exit 1
fi

set -a
source "$CREDS_FILE"
set +a

# ============================================
# Create health check script
# ============================================
echo -e "${YELLOW}==> Creating /usr/local/bin/ai-consultant-health-monitor${NC}"

mkdir -p /usr/local/bin
cat > /usr/local/bin/ai-consultant-health-monitor <<'HEALTH_EOF'
#!/usr/bin/env bash
# Health monitor: checks every service, sends Telegram on failure
# Run by systemd timer every 5 minutes
set -uo pipefail

CREDS_FILE="/etc/ai-consultant/telegram.env"
PROJECT_DIR="/opt/ai-consultant"
STATE_FILE="/var/lib/ai-consultant/health-state"
ALERT_COOLDOWN=1800  # 30 min between same alerts

mkdir -p "$(dirname "$STATE_FILE")"

if [ -f "$CREDS_FILE" ]; then
  set -a
  source "$CREDS_FILE"
  set +a
fi

source /opt/ai-consultant/scripts/server/telegram-notify.sh 2>/dev/null || {
  echo "[monitor] telegram-notify.sh not found"
  exit 0
}

cd "$PROJECT_DIR" || exit 0

# Get all services and their status
FAILED_SERVICES=()
HEALTHY_COUNT=0
TOTAL_COUNT=0

while IFS= read -r line; do
  SERVICE=$(echo "$line" | awk '{print $1}')
  STATE=$(echo "$line" | awk '{print $2}')
  HEALTH=$(echo "$line" | awk '{print $3}')
  TOTAL_COUNT=$((TOTAL_COUNT + 1))

  if [ "$STATE" != "Up" ] && [ "$STATE" != "running" ]; then
    FAILED_SERVICES+=("$SERVICE ($STATE)")
  elif [ "$HEALTH" = "unhealthy" ]; then
    FAILED_SERVICES+=("$SERVICE (unhealthy)")
  else
    HEALTHY_COUNT=$((HEALTHY_COUNT + 1))
  fi
done < <(docker compose -f docker-compose.yml ps 2>/dev/null | tail -n +2 | grep -v '^$' || true)

# If no failures, no notification
if [ ${#FAILED_SERVICES[@]} -eq 0 ]; then
  # Reset state file so future failures can alert
  rm -f "$STATE_FILE"
  exit 0
fi

# Cooldown check
ALERT_KEY=$(echo "${FAILED_SERVICES[@]}" | md5sum | awk '{print $1}')
NOW=$(date +%s)

if [ -f "$STATE_FILE" ]; then
  source "$STATE_FILE"
  if [ "${LAST_ALERT_KEY:-}" = "$ALERT_KEY" ] && \
     [ $((NOW - ${LAST_ALERT_TIME:-0})) -lt $ALERT_COOLDOWN ]; then
    # Same alert, still in cooldown
    exit 0
  fi
fi

# Send alert
SERVER_IP=$(curl -s --max-time 5 ifconfig.me 2>/dev/null || echo "unknown")
FAILED_LIST=$(printf '  • %s\n' "${FAILED_SERVICES[@]}")

tg_error "🚨 *Service Health Alert*

*Server:* \`${SERVER_IP}\`
*Healthy:* ${HEALTHY_COUNT}/${TOTAL_COUNT}
*Failed:*
${FAILED_LIST}

*Actions:*
• Check: \`ssh server 'docker compose ps'\`
• Logs: \`ssh server 'docker logs <service>'\`
• Restart: \`ssh server 'cd /opt/ai-consultant && docker compose restart <service>'\`"

# Save state
cat > "$STATE_FILE" <<EOF
LAST_ALERT_KEY=${ALERT_KEY}
LAST_ALERT_TIME=${NOW}
EOF
HEALTH_EOF

chmod +x /usr/local/bin/ai-consultant-health-monitor
echo -e "${GREEN}✓ Health check script installed${NC}"

# ============================================
# Create systemd service
# ============================================
echo -e "${YELLOW}==> Creating systemd service + timer${NC}"

cat > /etc/systemd/system/ai-consultant-health.service <<EOF
[Unit]
Description=AI Consultant Health Monitor
After=docker.service
Requires=docker.service

[Service]
Type=oneshot
ExecStart=/usr/local/bin/ai-consultant-health-monitor
User=root
WorkingDirectory=${PROJECT_DIR}

[Install]
WantedBy=multi-user.target
EOF

cat > /etc/systemd/system/ai-consultant-health.timer <<'EOF'
[Unit]
Description=Run AI Consultant health monitor every 5 minutes
Requires=ai-consultant-health.service

[Timer]
OnBootSec=2min
OnUnitActiveSec=5min
AccuracySec=30s
Persistent=true

[Install]
WantedBy=timers.target
EOF

# ============================================
# Enable and start
# ============================================
systemctl daemon-reload
systemctl enable ai-consultant-health.timer
systemctl start ai-consultant-health.timer

echo -e "${GREEN}✓ Health monitor enabled${NC}"
echo ""
echo "Status:"
systemctl status ai-consultant-health.timer --no-pager | head -10
echo ""
echo "Test (run once now):"
echo "  sudo systemctl start ai-consultant-health.service"
echo ""
echo "View logs:"
echo "  sudo journalctl -u ai-consultant-health.service -f"
