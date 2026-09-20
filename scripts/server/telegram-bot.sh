#!/usr/bin/env bash
# Telegram bot daemon for AI Consultant
# Long-polling implementation in pure bash + curl + jq
# Runs as systemd service
#
# Commands:
#   /start       - Welcome message
#   /help        - Show all commands
#   /status      - Quick health check
#   /services    - List all services with status
#   /metrics     - GPU, disk, memory
#   /logs <svc>  - Last 50 lines of service logs
#   /restart <svc> - Restart service (requires confirmation)
#   /restart-yes <svc> - Confirm restart
#   /deploy      - Trigger deploy (requires confirmation)
#
# Security: only responds to TELEGRAM_CHAT_ID

set -uo pipefail

CREDS_FILE="/etc/ai-consultant/telegram.env"
PROJECT_DIR="${PROJECT_DIR:-/opt/ai-consultant}"
LOG_PREFIX="[telegram-bot]"
OFFSET=0
POLL_TIMEOUT=30
RESTART_PENDING_FILE="/tmp/ai-consultant-restart-pending"

# ============================================
# Load credentials
# ============================================
if [ -f "$CREDS_FILE" ]; then
  set -a
  source "$CREDS_FILE"
  set +a
fi

if [ -z "${TELEGRAM_BOT_TOKEN:-}" ] || [ -z "${TELEGRAM_CHAT_ID:-}" ]; then
  echo "${LOG_PREFIX} ERROR: Telegram not configured" >&2
  exit 1
fi

source "$(dirname "$0")/telegram-notify.sh"

API="https://api.telegram.org/bot${TELEGRAM_BOT_TOKEN}"
ALLOWED_CHAT_ID="$TELEGRAM_CHAT_ID"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# ============================================
# Helper: send a message to a specific chat
# ============================================
send_msg() {
  local chat_id="$1"
  local text="$2"
  local parse_mode="${3:-Markdown}"

  curl -s -X POST "$API/sendMessage" \
    -H "Content-Type: application/json" \
    -d "$(jq -n \
      --arg cid "$chat_id" \
      --arg txt "$text" \
      --arg pm "$parse_mode" \
      '{chat_id: $cid, text: $txt, parse_mode: $pm}')" \
    --max-time 10 >/dev/null 2>&1
}

# ============================================
# Helper: check if sender is allowed
# ============================================
is_allowed() {
  local chat_id="$1"
  [ "$chat_id" = "$ALLOWED_CHAT_ID" ]
}

# ============================================
# Command: /start
# ============================================
cmd_start() {
  send_msg "$1" "🤖 *AI Consultant Bot*

I'll notify you about:
• 🚀 Deploys (start/success/failure)
• 🚨 Service crashes
• 📊 Daily morning report

*Available commands:*
/help - Show all commands
/status - Quick health check
/services - List all services
/metrics - GPU, disk, memory
/logs <service> - Get last 50 lines
/restart <service> - Restart a service
/deploy - Trigger deploy

*Service name examples:*
\`/logs avatar-service\`
\`/restart orchestrator\`
\`/restart llm-service\`
"
}

# ============================================
# Command: /help
# ============================================
cmd_help() {
  send_msg "$1" "📖 *Available Commands*

*Status:*
/status - Overall health summary
/services - Per-service status
/metrics - GPU/Disk/Memory

*Operations:*
/logs <service> - Last 50 log lines
/restart <service> - Restart (needs confirm)
/deploy - Trigger full deploy (needs confirm)

*Info:*
/start - Welcome message
/help - This help

*Examples:*
\`/logs avatar-service\`
\`/restart orchestrator\`
\`/restart llm-service\`
"
}

# ============================================
# Command: /status
# ============================================
cmd_status() {
  cd "$PROJECT_DIR" 2>/dev/null || { send_msg "$1" "❌ Cannot access $PROJECT_DIR"; return; }

  local up=0 total=0
  local down=()

  while IFS= read -r line; do
    [ -z "$line" ] && continue
    local svc state
    svc=$(echo "$line" | awk '{print $1}')
    state=$(echo "$line" | awk '{print $2}')
    [ "$svc" = "NAME" ] && continue
    total=$((total + 1))
    if [ "$state" = "Up" ] || [ "$state" = "running" ]; then
      up=$((up + 1))
    else
      down+=("$svc")
    fi
  done < <(docker compose -f docker-compose.yml ps 2>/dev/null | tail -n +2)

  local emoji="🟢"
  [ ${#down[@]} -gt 0 ] && emoji="🟡"
  [ ${#down[@]} -gt 3 ] && emoji="🔴"

  local down_list=""
  for svc in "${down[@]}"; do
    down_list="${down_list}  • \`${svc}\`\n"
  done

  local msg="${emoji} *Services:* ${up}/${total} up
*Server:* \`$(hostname)\`
*Time:* \`$(date '+%H:%M %Z')\`"

  if [ -n "$down_list" ]; then
    msg="${msg}

*Down:*
${down_list}"
  fi

  send_msg "$1" "$msg"
}

# ============================================
# Command: /services - full list
# ============================================
cmd_services() {
  cd "$PROJECT_DIR" 2>/dev/null || { send_msg "$1" "❌ Cannot access $PROJECT_DIR"; return; }

  local msg="📋 *Services:*\n\n"
  msg+="\`\`\`\n"
  msg+="$(docker compose -f docker-compose.yml ps 2>/dev/null | tail -n +2)\n"
  msg+="\`\`\`"

  send_msg "$1" "$msg"
}

# ============================================
# Command: /metrics
# ============================================
cmd_metrics() {
  local msg="📊 *System Metrics*

"

  # GPU
  if command -v nvidia-smi &>/dev/null && nvidia-smi &>/dev/null 2>&1; then
    local gpu_name gpu_used gpu_total gpu_pct util temp
    gpu_name=$(nvidia-smi --query-gpu=name --format=csv,noheader | head -1)
    gpu_used=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | head -1)
    gpu_total=$(nvidia-smi --query-gpu=memory.total --format=csv,noheader,nounits | head -1)
    gpu_pct=$((gpu_used * 100 / gpu_total))
    util=$(nvidia-smi --query-gpu=utilization.gpu --format=csv,noheader,nounits | head -1)
    temp=$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader,nounits | head -1)
    msg+="*GPU:* ${gpu_name}
  VRAM: ${gpu_used}/${gpu_total} MB (${gpu_pct}%)
  Util: ${util}%, Temp: ${temp}°C

"
  fi

  # Disk
  local disk_pct disk_used disk_total
  disk_pct=$(df / | tail -1 | awk '{print $5}' | tr -d '%')
  disk_used=$(df -BG / | tail -1 | awk '{print $3}' | tr -d 'G')
  disk_total=$(df -BG / | tail -1 | awk '{print $2}' | tr -d 'G')
  msg+="*Disk:* ${disk_used}/${disk_total} GB (${disk_pct}% used)

"

  # Memory
  local mem_total mem_used mem_pct
  mem_total=$(grep MemTotal /proc/meminfo | awk '{print int($2/1024/1024)}')
  mem_used=$((mem_total - $(grep MemAvailable /proc/meminfo | awk '{print int($2/1024/1024)}')))
  mem_pct=$((mem_used * 100 / mem_total))
  msg+="*Memory:* ${mem_used}/${mem_total} GB (${mem_pct}% used)"

  send_msg "$1" "$msg"
}

# ============================================
# Command: /logs <service>
# ============================================
cmd_logs() {
  local chat_id="$1"
  local service="$2"

  if [ -z "$service" ]; then
    send_msg "$chat_id" "❌ Usage: \`/logs <service-name>\`

Example: \`/logs avatar-service\`"
    return
  fi

  # Validate service exists
  cd "$PROJECT_DIR" 2>/dev/null || { send_msg "$chat_id" "❌ Cannot access $PROJECT_DIR"; return; }
  if ! docker compose -f docker-compose.yml config --services 2>/dev/null | grep -q "^${service}$"; then
    send_msg "$chat_id" "❌ Service \`${service}\` not found

Use \`/services\` to see all available services."
    return
  fi

  # Get logs
  local logs
  logs=$(docker logs --tail 50 "ai-consultant-${service%-service}" 2>&1 | tail -c 3500)
  if [ -z "$logs" ]; then
    logs=$(docker compose -f docker-compose.yml logs --tail 50 "$service" 2>&1 | tail -c 3500)
  fi

  if [ -z "$logs" ]; then
    send_msg "$chat_id" "⚠️ No logs for \`${service}\`"
    return
  fi

  # Format as code block
  send_msg "$chat_id" "📜 *Logs for \`${service}\`:*

\`\`\`
${logs}
\`\`\`"
}

# ============================================
# Command: /restart <service>
# ============================================
cmd_restart() {
  local chat_id="$1"
  local service="$2"

  if [ -z "$service" ]; then
    send_msg "$chat_id" "❌ Usage: \`/restart <service-name>\`

Example: \`/restart avatar-service\`"
    return
  fi

  # Validate
  cd "$PROJECT_DIR" 2>/dev/null || { send_msg "$chat_id" "❌ Cannot access $PROJECT_DIR"; return; }
  if ! docker compose -f docker-compose.yml config --services 2>/dev/null | grep -q "^${service}$"; then
    send_msg "$chat_id" "❌ Service \`${service}\` not found

Use \`/services\` to see all available services."
    return
  fi

  # Check if there's already a pending restart
  if [ -f "$RESTART_PENDING_FILE" ]; then
    send_msg "$chat_id" "⚠️ Another restart is already pending. Confirm or cancel it first."
    return
  fi

  # Save pending state
  echo "$service" > "$RESTART_PENDING_FILE"

  send_msg "$chat_id" "⚠️ *Confirm restart of \`${service}\`*

This will:
• Stop the container
• Start it again
• ~5-10 seconds downtime

To confirm, send:
\`/restart-yes ${service}\`

To cancel, just ignore this message."
}

# ============================================
# Command: /restart-yes <service>
# ============================================
cmd_restart_yes() {
  local chat_id="$1"
  local service="$2"

  if [ -z "$service" ] || [ ! -f "$RESTART_PENDING_FILE" ]; then
    send_msg "$chat_id" "❌ No pending restart. Use \`/restart <service>\` first."
    return
  fi

  local pending
  pending=$(cat "$RESTART_PENDING_FILE")
  if [ "$pending" != "$service" ]; then
    send_msg "$chat_id" "❌ Pending restart is for \`${pending}\`, not \`${service}\`"
    return
  fi

  rm -f "$RESTART_PENDING_FILE"

  # Do the restart
  send_msg "$chat_id" "🔄 Restarting \`${service}\`..."
  cd "$PROJECT_DIR" 2>/dev/null || { send_msg "$chat_id" "❌ Cannot access $PROJECT_DIR"; return; }

  if docker compose -f docker-compose.yml restart "$service" 2>&1 | tail -5; then
    # Wait a bit
    sleep 3
    # Check status
    local state
    state=$(docker compose -f docker-compose.yml ps "$service" --format json 2>/dev/null | jq -r '.State // "unknown"' 2>/dev/null)
    send_msg "$chat_id" "✅ \`${service}\` restarted (state: ${state})"
  else
    send_msg "$chat_id" "❌ Failed to restart \`${service}\`

Check: \`ssh $(hostname) 'cd ${PROJECT_DIR} && docker compose ps ${service}'\`"
  fi
}

# ============================================
# Command: /deploy
# ============================================
cmd_deploy() {
  local chat_id="$1"
  send_msg "$chat_id" "⚠️ *Confirm full deploy*

This will:
• Pull latest code
• Rebuild Docker images
• Restart all services
• ~5-15 minutes downtime

To confirm, send:
\`/deploy-yes\`"
  echo "pending" > /tmp/ai-consultant-deploy-pending
}

cmd_deploy_yes() {
  local chat_id="$1"
  if [ ! -f /tmp/ai-consultant-deploy-pending ]; then
    send_msg "$chat_id" "❌ No pending deploy. Use \`/deploy\` first."
    return
  fi
  rm -f /tmp/ai-consultant-deploy-pending

  send_msg "$chat_id" "🚀 Starting deploy..."
  bash "$SCRIPT_DIR/deploy-with-notify.sh" "make deploy-11gb" 2>&1 | tail -20
}

# ============================================
# Main loop
# ============================================
main() {
  echo "${LOG_PREFIX} Bot started, chat_id=${ALLOWED_CHAT_ID}"

  # Send startup message
  tg_send "🤖 Bot online

Send /help to see commands."

  while true; do
    local response
    response=$(curl -s "$API/getUpdates" \
      --data-urlencode "offset=$OFFSET" \
      --data-urlencode "timeout=$POLL_TIMEOUT" \
      --data-urlencode "allowed_updates=[\"message\"]" \
      --max-time $((POLL_TIMEOUT + 5)) 2>/dev/null)

    if [ -z "$response" ]; then
      sleep 1
      continue
    fi

    # Check for API errors
    if ! echo "$response" | jq -e '.ok == true' >/dev/null 2>&1; then
      echo "${LOG_PREFIX} API error: $response" >&2
      sleep 5
      continue
    fi

    # Process each update
    local count
    count=$(echo "$response" | jq -r '.result | length')

    for i in $(seq 0 $((count - 1))); do
      local update_id chat_id text cmd args

      update_id=$(echo "$response" | jq -r ".result[$i].update_id")
      chat_id=$(echo "$response" | jq -r ".result[$i].message.chat.id")
      text=$(echo "$response" | jq -r ".result[$i].message.text // \"\"")

      OFFSET=$((update_id + 1))

      # Security: only respond to allowed chat
      if ! is_allowed "$chat_id"; then
        send_msg "$chat_id" "⛔ Unauthorized. This bot is private."
        continue
      fi

      # Parse command
      cmd=$(echo "$text" | awk '{print $1}')
      args=$(echo "$text" | awk '{$1=""; print $0}' | xargs)

      case "$cmd" in
        /start)     cmd_start "$chat_id" ;;
        /help|/h)   cmd_help "$chat_id" ;;
        /status|/s) cmd_status "$chat_id" ;;
        /services)  cmd_services "$chat_id" ;;
        /metrics|/m) cmd_metrics "$chat_id" ;;
        /logs|/l)   cmd_logs "$chat_id" "$args" ;;
        /restart|/r) cmd_restart "$chat_id" "$args" ;;
        /restart-yes) cmd_restart_yes "$chat_id" "$args" ;;
        /deploy)    cmd_deploy "$chat_id" ;;
        /deploy-yes) cmd_deploy_yes "$chat_id" ;;
        "")
          # ignore empty messages
          ;;
        *)
          send_msg "$chat_id" "❓ Unknown command: \`${cmd}\`

Send /help to see available commands."
          ;;
      esac
    done
  done
}

# Handle signals
trap 'echo "${LOG_PREFIX} Shutting down"; exit 0' SIGTERM SIGINT

main
