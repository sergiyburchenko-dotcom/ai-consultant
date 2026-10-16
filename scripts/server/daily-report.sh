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

# Get services status (Up = process running; Healthy = healthcheck passing;
# these differ: a frozen process can be Up while deaf — see 2026-10-16 incident)
SERVICES_TOTAL=0
SERVICES_UP=0
SERVICES_DOWN=()
SERVICES_UNHEALTHY=()

# Go-template format: stable columns regardless of compose version
# (the human table puts STATUS in column 6 with spaces — unparseable).
# State: running|restarting|exited|...  Health: healthy|unhealthy|starting|empty
while IFS= read -r line; do
  [ -z "$line" ] && continue
  SERVICE=$(echo "$line" | awk '{print $1}')
  STATE=$(echo "$line" | awk '{print $2}')
  HEALTH=$(echo "$line" | awk '{print $3}')

  SERVICES_TOTAL=$((SERVICES_TOTAL + 1))

  if [ "$STATE" = "running" ] || [ "$STATE" = "restarting" ]; then
    SERVICES_UP=$((SERVICES_UP + 1))
    [ "$HEALTH" = "unhealthy" ] && SERVICES_UNHEALTHY+=("$SERVICE")
  else
    SERVICES_DOWN+=("$SERVICE ($STATE)")
  fi
done < <(timeout 60 docker compose -f docker-compose.yml ps --format '{{.Name}} {{.State}} {{.Health}}' 2>/dev/null | sort -u)

# Build service section (honest labels: up != healthy)
if [ ${#SERVICES_DOWN[@]} -eq 0 ] && [ ${#SERVICES_UNHEALTHY[@]} -eq 0 ]; then
  echo "🟢 *Services:* ${SERVICES_UP}/${SERVICES_TOTAL} up" >> "$REPORT_FILE"
else
  echo "🔴 *Services:* ${SERVICES_UP}/${SERVICES_TOTAL} up (${#SERVICES_DOWN[@]} down, ${#SERVICES_UNHEALTHY[@]} unhealthy)" >> "$REPORT_FILE"
  for svc in "${SERVICES_DOWN[@]}"; do
    echo "   • ❌ \`$svc\`" >> "$REPORT_FILE"
  done
  for svc in "${SERVICES_UNHEALTHY[@]}"; do
    echo "   • 🤒 \`$svc (unhealthy)\`" >> "$REPORT_FILE"
  done
fi
echo "" >> "$REPORT_FILE"

# ============================================
# Public endpoints (user-facing truth: would have caught the 2026-10-16
# outage, when all containers were Up but nginx returned 502)
# ============================================
probe_code() {
  curl -sk --max-time 10 -o /dev/null -w '%{http_code}' "$1" 2>/dev/null || echo "000"
}

FRONT_CODE=$(probe_code "https://localhost/")
API_CODE=$(probe_code "https://localhost/api/v1/health/")

if [ "$FRONT_CODE" = "200" ] && [ "$API_CODE" = "200" ]; then
  echo "🟢 *Public site:* HTTPS ${FRONT_CODE}, API ${API_CODE}" >> "$REPORT_FILE"
else
  echo "🔴 *Public site:* HTTPS ${FRONT_CODE}, API ${API_CODE}" >> "$REPORT_FILE"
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

# Currently unhealthy containers (live check: compose HEALTH column is
# unreliable — journald has no container health events, so count directly)
if [ ${#SERVICES_UNHEALTHY[@]} -gt 0 ]; then
  echo "   • 🔴 Unhealthy now: ${SERVICES_UNHEALTHY[*]}" >> "$REPORT_FILE"
else
  echo "   • 🟢 Unhealthy now: 0" >> "$REPORT_FILE"
fi

# Last deploy (git log, not .git/HEAD mtime: mtime changes on any
# fetch/checkout and lies about the last actual commit)
LAST_COMMIT_TS=$(git -C "$PROJECT_DIR" log -1 --format=%ct 2>/dev/null || echo "")
if [ -n "$LAST_COMMIT_TS" ]; then
  LAST_COMMIT_AGO=$((($(date +%s) - LAST_COMMIT_TS) / 3600))
  if [ "$LAST_COMMIT_AGO" -lt 24 ]; then
    echo "   • 🚀 Last commit: ${LAST_COMMIT_AGO}h ago" >> "$REPORT_FILE"
  else
    echo "   • 📅 Last commit: ${LAST_COMMIT_AGO}h ago" >> "$REPORT_FILE"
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
# Backups (freshness of the newest artifact across all backup sets)
# ============================================
BACKUP_DIR="${BACKUP_DIR:-$PROJECT_DIR/backups}"
NEWEST_BACKUP=$(find "$BACKUP_DIR" -type f -printf '%T@ %p\n' 2>/dev/null | sort -n | tail -1 || echo "")
if [ -n "$NEWEST_BACKUP" ]; then
  NEWEST_TS=$(echo "$NEWEST_BACKUP" | awk '{print int($1)}')
  BACKUP_AGE_H=$((($(date +%s) - NEWEST_TS) / 3600))
  BACKUP_SETS=$(find "$BACKUP_DIR" -mindepth 1 -maxdepth 1 -type d 2>/dev/null | wc -l)
  if [ "$BACKUP_AGE_H" -gt 30 ]; then
    echo "🔴 *Backups:* newest ${BACKUP_AGE_H}h ago (${BACKUP_SETS} sets)" >> "$REPORT_FILE"
  else
    echo "🟢 *Backups:* newest ${BACKUP_AGE_H}h ago (${BACKUP_SETS} sets)" >> "$REPORT_FILE"
  fi
else
  echo "⚪ *Backups:* no artifacts found in ${BACKUP_DIR}" >> "$REPORT_FILE"
fi
echo "" >> "$REPORT_FILE"

# ============================================
# Public URL (https on 443: port 3000 is NOT published since lockdown)
# ============================================
PUBLIC_IP=$(curl -s --max-time 5 ifconfig.me 2>/dev/null)
if [ -n "$PUBLIC_IP" ]; then
  echo "🌐 *URL:* https://${PUBLIC_IP}/" >> "$REPORT_FILE"
  echo "" >> "$REPORT_FILE"
fi

# ============================================
# Send
# ============================================
REPORT=$(cat "$REPORT_FILE")
tg_send "$REPORT"

# Update baseline for tomorrow's comparison (best-effort: datadir may be root-owned)
( mkdir -p "$(dirname "$BASELINE_FILE")" && df -BG / | tail -1 | awk '{print $3}' | tr -d 'G' > "$BASELINE_FILE" ) 2>/dev/null || true

# Cleanup old reports (keep last 7 days; || true: /tmp holds other users'
# files we cannot delete — cleanup must never fail the whole report)
find /tmp -name "daily-report-*.md" -mtime +7 -delete 2>/dev/null || true
