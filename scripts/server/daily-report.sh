#!/usr/bin/env bash
# Daily AI Consultant status report
# Runs via systemd timer (default 09:00 Kyiv time)
# Sends comprehensive status to Telegram
#
# Usage: sudo bash scripts/server/daily-report.sh
#   Or:  sudo make daily-report

set -uo pipefail

CREDS_FILE="/etc/ai-consultant/telegram.env"
PROJECT_DIR="${PROJECT_DIR:-/opt/ai-consultant}"
# mktemp: never collides with stale files from other users/runs (P8-S1 fix)
REPORT_FILE="$(mktemp /tmp/daily-report-XXXXXX.md)"

if [ -f "$CREDS_FILE" ]; then
  set -a
  source "$CREDS_FILE"
  set +a
fi

source "$(dirname "$0")/telegram-notify.sh"

# ============================================
# Header
# ============================================
{
  echo "🌅 *AI Consultant — Daily Report*"
  echo "📅 \`$(date '+%Y-%m-%d %H:%M %Z')\`"
  echo ""
} > "$REPORT_FILE"

# ============================================
# Service status
# ============================================
cd "$PROJECT_DIR" 2>/dev/null || {
  echo "❌ Cannot access $PROJECT_DIR" | tee -a "$REPORT_FILE"
  tg_send "$(cat "$REPORT_FILE")"
  exit 1
}

# Get services status
SERVICES_TOTAL=0
SERVICES_UP=0
SERVICES_DOWN=()
SERVICES_HEALTHY=0

while IFS= read -r line; do
  [ -z "$line" ] && continue
  SERVICE=$(echo "$line" | awk '{print $1}')
  STATE=$(echo "$line" | awk '{print $2}')
  HEALTH=$(echo "$line" | awk '{print $3}')

  # Skip header
  [ "$SERVICE" = "NAME" ] && continue

  SERVICES_TOTAL=$((SERVICES_TOTAL + 1))

  if [ "$STATE" = "Up" ] || [ "$STATE" = "running" ]; then
    SERVICES_UP=$((SERVICES_UP + 1))
    [ "$HEALTH" != "unhealthy" ] && SERVICES_HEALTHY=$((SERVICES_HEALTHY + 1))
  else
    SERVICES_DOWN+=("$SERVICE ($STATE)")
  fi
done < <(timeout 60 docker compose -f docker-compose.yml ps 2>/dev/null | tail -n +2)

# Build service section
if [ ${#SERVICES_DOWN[@]} -eq 0 ]; then
  echo "🟢 *Services:* ${SERVICES_UP}/${SERVICES_TOTAL} healthy" >> "$REPORT_FILE"
else
  echo "🟡 *Services:* ${SERVICES_UP}/${SERVICES_TOTAL} up (${#SERVICES_DOWN[@]} down)" >> "$REPORT_FILE"
  for svc in "${SERVICES_DOWN[@]}"; do
    echo "   • ❌ \`$svc\`" >> "$REPORT_FILE"
  done
fi
echo "" >> "$REPORT_FILE"

# ============================================
# GPU
# ============================================
if command -v nvidia-smi &>/dev/null && nvidia-smi &>/dev/null; then
  GPU_NAME=$(nvidia-smi --query-gpu=name --format=csv,noheader | head -1)
  GPU_MEM_USED=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | head -1)
  GPU_MEM_TOTAL=$(nvidia-smi --query-gpu=memory.total --format=csv,noheader,nounits | head -1)
  GPU_UTIL=$(nvidia-smi --query-gpu=utilization.gpu --format=csv,noheader,nounits | head -1)
  GPU_TEMP=$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader,nounits | head -1)

  GPU_MEM_PCT=$((GPU_MEM_USED * 100 / GPU_MEM_TOTAL))

  if [ "$GPU_MEM_PCT" -gt 90 ]; then
    EMOJI="🔴"
  elif [ "$GPU_MEM_PCT" -gt 70 ]; then
    EMOJI="🟡"
  else
    EMOJI="🟢"
  fi

  echo "${EMOJI} *GPU:* ${GPU_NAME}" >> "$REPORT_FILE"
  echo "   • VRAM: ${GPU_MEM_USED}/${GPU_MEM_TOTAL} MB (${GPU_MEM_PCT}%)" >> "$REPORT_FILE"
  echo "   • Util: ${GPU_UTIL}%, Temp: ${GPU_TEMP}°C" >> "$REPORT_FILE"
  echo "" >> "$REPORT_FILE"
else
  echo "⚪ *GPU:* not available" >> "$REPORT_FILE"
  echo "" >> "$REPORT_FILE"
fi

# ============================================
# Disk
# ============================================
DISK_TOTAL_GB=$(df -BG / | tail -1 | awk '{print $2}' | tr -d 'G')
DISK_USED_GB=$(df -BG / | tail -1 | awk '{print $3}' | tr -d 'G')
DISK_AVAIL_GB=$(df -BG / | tail -1 | awk '{print $4}' | tr -d 'G')
DISK_PCT=$(df / | tail -1 | awk '{print $5}' | tr -d '%')

if [ "$DISK_PCT" -gt 90 ]; then
  EMOJI="🔴"
elif [ "$DISK_PCT" -gt 75 ]; then
  EMOJI="🟡"
else
  EMOJI="🟢"
fi

echo "${EMOJI} *Disk:* ${DISK_USED_GB}/${DISK_TOTAL_GB} GB (${DISK_PCT}% used, ${DISK_AVAIL_GB} GB free)" >> "$REPORT_FILE"

# Docker-specific disk usage
DOCKER_SIZE=$(docker system df --format '{{.Size}}' 2>/dev/null | head -1 || echo "unknown")
echo "   • Docker: ${DOCKER_SIZE}" >> "$REPORT_FILE"
echo "" >> "$REPORT_FILE"

# ============================================
# Memory
# ============================================
MEM_TOTAL=$(grep MemTotal /proc/meminfo | awk '{print int($2/1024/1024)}')
MEM_AVAIL=$(grep MemAvailable /proc/meminfo | awk '{print int($2/1024/1024)}')
MEM_USED=$((MEM_TOTAL - MEM_AVAIL))
MEM_PCT=$((MEM_USED * 100 / MEM_TOTAL))

if [ "$MEM_PCT" -gt 90 ]; then
  EMOJI="🔴"
elif [ "$MEM_PCT" -gt 75 ]; then
  EMOJI="🟡"
else
  EMOJI="🟢"
fi

echo "${EMOJI} *Memory:* ${MEM_USED}/${MEM_TOTAL} GB (${MEM_PCT}% used)" >> "$REPORT_FILE"
echo "" >> "$REPORT_FILE"

# ============================================
# Last 24h events
# ============================================
echo "📊 *Last 24 hours:*" >> "$REPORT_FILE"

# OOM events (|| true: grep -c exits 1 on zero matches, keep its "0" output)
OOM_COUNT=$(journalctl --since "24 hours ago" 2>/dev/null | grep -ci "out of memory\|oom-killer\|killed process" || true)
OOM_COUNT=${OOM_COUNT:-0}
if [ "$OOM_COUNT" -gt 0 ]; then
  echo "   • 🔴 OOM events: $OOM_COUNT" >> "$REPORT_FILE"
else
  echo "   • 🟢 OOM events: 0" >> "$REPORT_FILE"
fi

# Service restarts (--until bounds docker events, otherwise it follows forever
# and hangs the oneshot: root cause of the Jun-07 stuck unit)
SVC_RESTARTS=$(timeout 30 docker events --since 24h --until "$(date +%s)" --filter event=restart 2>/dev/null | wc -l || true)
SVC_RESTARTS=${SVC_RESTARTS:-0}
if [ "$SVC_RESTARTS" -gt 0 ]; then
  echo "   • 🟡 Container restarts: $SVC_RESTARTS" >> "$REPORT_FILE"
else
  echo "   • 🟢 Container restarts: 0" >> "$REPORT_FILE"
fi

# Failed health checks
HEALTH_FAILS=$(journalctl --since "24 hours ago" -u "ai-consultant*" --no-pager 2>/dev/null | grep -ci "unhealthy\|healthcheck failed" || true)
HEALTH_FAILS=${HEALTH_FAILS:-0}
if [ "$HEALTH_FAILS" -gt 0 ]; then
  echo "   • 🟡 Health check failures: $HEALTH_FAILS" >> "$REPORT_FILE"
else
  echo "   • 🟢 Health check failures: 0" >> "$REPORT_FILE"
fi

# Last deploy
LAST_DEPLOY=$(stat -c %Y "$PROJECT_DIR/.git/HEAD" 2>/dev/null)
if [ -n "$LAST_DEPLOY" ]; then
  LAST_DEPLOY_AGO=$((($(date +%s) - LAST_DEPLOY) / 3600))
  if [ "$LAST_DEPLOY_AGO" -lt 24 ]; then
    echo "   • 🚀 Last commit: ${LAST_DEPLOY_AGO}h ago" >> "$REPORT_FILE"
  else
    echo "   • 📅 Last commit: ${LAST_DEPLOY_AGO}h ago" >> "$REPORT_FILE"
  fi
fi

# Disk growth (from yesterday's baseline if available)
BASELINE_FILE="/var/lib/ai-consultant/disk-baseline"
if [ -f "$BASELINE_FILE" ]; then
  YESTERDAY=$(cat "$BASELINE_FILE")
  TODAY=$(df -BG / | tail -1 | awk '{print $3}' | tr -d 'G')
  GROWTH=$((TODAY - YESTERDAY))
  if [ "$GROWTH" -gt 5 ]; then
    echo "   • 🟡 Disk growth: +${GROWTH} GB (24h)" >> "$REPORT_FILE"
  else
    echo "   • 🟢 Disk growth: +${GROWTH} GB (24h)" >> "$REPORT_FILE"
  fi
fi
echo "" >> "$REPORT_FILE"

# ============================================
# Public URL
# ============================================
PUBLIC_IP=$(curl -s --max-time 5 ifconfig.me 2>/dev/null)
if [ -n "$PUBLIC_IP" ]; then
  echo "🌐 *URL:* http://${PUBLIC_IP}:3000" >> "$REPORT_FILE"
  echo "" >> "$REPORT_FILE"
fi

# ============================================
# Send
# ============================================
REPORT=$(cat "$REPORT_FILE")
tg_send "$REPORT"

# Update baseline for tomorrow's comparison (best-effort: datadir may be root-owned)
( mkdir -p "$(dirname "$BASELINE_FILE")" && df -BG / | tail -1 | awk '{print $3}' | tr -d 'G' > "$BASELINE_FILE" ) 2>/dev/null || true

# Cleanup old reports (keep last 7 days)
find /tmp -name "daily-report-*.md" -mtime +7 -delete 2>/dev/null
