#!/usr/bin/env bash
# Deploy wrapper that sends Telegram notifications
#
# Wraps any deploy command with start/progress/done notifications
#
# Usage:
#   sudo bash scripts/server/deploy-with-notify.sh deploy-11gb
#   sudo bash scripts/server/deploy-with-notify.sh deploy
#   sudo bash scripts/server/deploy-with-notify.sh "make deploy-11gb REBUILD=1"
#
# Environment:
#   /etc/ai-consultant/telegram.env  - bot credentials (sourced if present)
#   DEPLOY_COMMAND_OVERRIDE         - skip Makefile, run raw command

set -uo pipefail

CREDS_FILE="/etc/ai-consultant/telegram.env"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="${PROJECT_DIR:-/opt/ai-consultant}"
START_TIME=$(date +%s)

# ============================================
# Load Telegram credentials
# ============================================
if [ -f "$CREDS_FILE" ]; then
  set -a
  source "$CREDS_FILE"
  set +a
fi

source "$SCRIPT_DIR/telegram-notify.sh"

# ============================================
# Gather server info
# ============================================
SERVER_IP=$(curl -s --max-time 5 ifconfig.me 2>/dev/null || hostname -I | awk '{print $1}')
HOSTNAME=$(hostname)
DEPLOY_CMD="${1:-make deploy-11gb}"
NOTIFY_DISABLED="${NOTIFY_DISABLED:-false}"

# ============================================
# Count services
# ============================================
if [ -f "$PROJECT_DIR/docker-compose.yml" ]; then
  SERVICES_TOTAL=$(grep -c "^  [a-z].*:" "$PROJECT_DIR/docker-compose.yml" || echo "18")
else
  SERVICES_TOTAL=18
fi

# ============================================
# Notification: start
# ============================================
if [ "$NOTIFY_DISABLED" != "true" ]; then
  tg_deploy_start "🚀 *Deploy Started*

*Server:* \`${HOSTNAME}\` (${SERVER_IP})
*Command:* \`${DEPLOY_CMD}\`
*Services:* ${SERVICES_TOTAL} total
*Time:* \`$(date '+%Y-%m-%d %H:%M:%S %Z')\`"
fi

# ============================================
# Run deploy with live progress
# ============================================
echo "==> Running: $DEPLOY_CMD"
echo ""

# Save original stdin for the subshell
LOG_FILE="/tmp/deploy-$(date +%Y%m%d-%H%M%S).log"

# Run the command, capture output
cd "$PROJECT_DIR" || {
  tg_error "❌ *Deploy Failed*

Cannot cd to ${PROJECT_DIR}"
  exit 1
}

START_NOTIFY=$(date +%s)

# Use timeout to avoid infinite hang
if timeout 1800 bash -c "$DEPLOY_CMD" 2>&1 | tee "$LOG_FILE"; then
  EXIT_CODE=0
else
  EXIT_CODE=${PIPESTATUS[0]}
fi

END_TIME=$(date +%s)
DURATION=$((END_TIME - START_TIME))
DURATION_FMT=$(printf '%dm %ds' $((DURATION/60)) $((DURATION%60)))

# ============================================
# Count healthy services
# ============================================
SERVICES_UP=0
if command -v docker &>/dev/null; then
  cd "$PROJECT_DIR"
  for svc in $(docker compose -f docker-compose.yml config --services 2>/dev/null); do
    if docker compose -f docker-compose.yml ps "$svc" 2>/dev/null | grep -q "Up\|running"; then
      SERVICES_UP=$((SERVICES_UP + 1))
    fi
  done
fi

# ============================================
# Notification: done / failed
# ============================================
if [ "$EXIT_CODE" -eq 0 ]; then
  if [ "$NOTIFY_DISABLED" != "true" ]; then
    tg_deploy_report "success" "$DURATION_FMT" "$SERVICES_UP" "$SERVICES_TOTAL" "$SERVER_IP"
  fi
  echo ""
  echo "✅ Deploy completed in $DURATION_FMT"
  echo "   Services: $SERVICES_UP/$SERVICES_TOTAL up"
  echo "   URL: http://${SERVER_IP}:3000"
  exit 0
else
  # Get last 20 lines of log for context
  ERROR_CONTEXT=$(tail -20 "$LOG_FILE" 2>/dev/null | head -c 800 || echo "no logs")

  if [ "$NOTIFY_DISABLED" != "true" ]; then
    tg_deploy_report "failure" "$DURATION_FMT" "$SERVICES_UP" "$SERVICES_TOTAL" "$SERVER_IP" "ssh ${HOSTNAME} 'cat ${LOG_FILE}'"
  fi

  echo ""
  echo "❌ Deploy failed after $DURATION_FMT (exit code: $EXIT_CODE)"
  echo "   Log: $LOG_FILE"
  echo "   Run: tail -50 $LOG_FILE"
  exit "$EXIT_CODE"
fi
