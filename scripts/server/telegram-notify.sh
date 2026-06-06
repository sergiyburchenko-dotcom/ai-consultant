#!/usr/bin/env bash
# Telegram notification library
# Source this file in other scripts: source telegram-notify.sh
#
# Required env vars:
#   TELEGRAM_BOT_TOKEN  - Bot token from @BotFather
#   TELEGRAM_CHAT_ID    - Your chat ID (or channel/group ID)
#
# Optional:
#   TELEGRAM_TOPIC_ID   - Topic ID in a group (for supergroups with topics)
#   TELEGRAM_SILENT     - "true" to send without sound
#   TELEGRAM_PARSE_MODE - "Markdown" (default) or "HTML" or "MarkdownV2"
#
# Usage:
#   source telegram-notify.sh
#   tg_send "Hello *world*"
#   tg_send_message "Deploy" "Started" "in_progress"
#   tg_emoji "✅" "Done" "All 18 services up"

set -uo pipefail

# ============================================
# Config
# ============================================
TELEGRAM_API="https://api.telegram.org/bot${TELEGRAM_BOT_TOKEN}/sendMessage"
TELEGRAM_PARSE_MODE="${TELEGRAM_PARSE_MODE:-Markdown}"
TELEGRAM_SILENT="${TELEGRAM_SILENT:-false}"
TELEGRAM_TIMEOUT="${TELEGRAM_TIMEOUT:-10}"

# ============================================
# Core function: send a message
# ============================================
tg_send() {
  local text="$1"
  local parse_mode="${2:-$TELEGRAM_PARSE_MODE}"
  local silent="${3:-$TELEGRAM_SILENT}"

  if [ -z "${TELEGRAM_BOT_TOKEN:-}" ] || [ -z "${TELEGRAM_CHAT_ID:-}" ]; then
    # Silent fallback when not configured
    return 0
  fi

  # Build payload
  local payload
  payload=$(jq -n \
    --arg chat_id "$TELEGRAM_CHAT_ID" \
    --arg text "$text" \
    --arg parse_mode "$parse_mode" \
    --argjson silent "$silent" \
    '{chat_id: $chat_id, text: $text, parse_mode: $parse_mode, disable_notification: $silent}')

  # Add topic if set
  if [ -n "${TELEGRAM_TOPIC_ID:-}" ]; then
    payload=$(echo "$payload" | jq --argjson topic "$TELEGRAM_TOPIC_ID" '. + {message_thread_id: $topic}')
  fi

  # Send
  local response
  response=$(curl -s -X POST "$TELEGRAM_API" \
    -H "Content-Type: application/json" \
    -d "$payload" \
    --max-time "$TELEGRAM_TIMEOUT" 2>/dev/null) || {
      echo "[telegram] Failed to send notification (network error)" >&2
      return 1
    }

  if echo "$response" | jq -e '.ok == true' >/dev/null 2>&1; then
    return 0
  else
    echo "[telegram] API error: $response" >&2
    return 1
  fi
}

# ============================================
# Convenience functions
# ============================================
tg_info()    { tg_send "ℹ️ $*"; }
tg_success() { tg_send "✅ $*"; }
tg_warn()    { tg_send "⚠️ $*"; }
tg_error()   { tg_send "❌ $*"; }
tg_deploy_start()    { tg_send "🚀 $*"; }
tg_deploy_progress() { tg_send "⏳ $*"; }
tg_deploy_done()     { tg_send "✅ $*"; }
tg_deploy_failed()   { tg_send "❌ $*"; }

# Send a structured message with title + body + status emoji
tg_message() {
  local title="$1"
  local body="$2"
  local status="${3:-info}"  # info | success | warning | error

  local emoji
  case "$status" in
    success) emoji="✅" ;;
    warning) emoji="⚠️" ;;
    error)   emoji="❌" ;;
    deploy)  emoji="🚀" ;;
    progress) emoji="⏳" ;;
    *)       emoji="ℹ️" ;;
  esac

  tg_send "${emoji} *${title}*
${body}"
}

# Send a formatted deploy report
tg_deploy_report() {
  local status="$1"  # success | failure
  local duration="$2"
  local services_up="$3"
  local services_total="$4"
  local server_ip="${5:-unknown}"
  local log_url="${6:-}"

  local emoji title body
  if [ "$status" = "success" ]; then
    emoji="✅"
    title="Deploy Successful"
    body="*Duration:* \`${duration}\`
*Services:* ${services_up}/${services_total} healthy
*URL:* http://${server_ip}:3000"
  else
    emoji="❌"
    title="Deploy Failed"
    body="*Duration:* \`${duration}\` before failure
*Services:* ${services_up}/${services_total} up
*Server:* ${server_ip}
*Logs:* \`${log_url}\`"
  fi

  tg_send "${emoji} *${title}*

${body}

\`$(date '+%Y-%m-%d %H:%M:%S %Z')\`"
}

# Test the connection
tg_test() {
  if [ -z "${TELEGRAM_BOT_TOKEN:-}" ]; then
    echo "❌ TELEGRAM_BOT_TOKEN not set"
    return 1
  fi
  if [ -z "${TELEGRAM_CHAT_ID:-}" ]; then
    echo "❌ TELEGRAM_CHAT_ID not set"
    return 1
  fi

  local bot_info
  bot_info=$(curl -s "https://api.telegram.org/bot${TELEGRAM_BOT_TOKEN}/getMe" 2>/dev/null)

  if echo "$bot_info" | jq -e '.ok == true' >/dev/null 2>&1; then
    local bot_name
    bot_name=$(echo "$bot_info" | jq -r '.result.username')
    echo "✅ Bot connected: @${bot_name}"
  else
    echo "❌ Invalid bot token"
    return 1
  fi

  if tg_send "🧪 Test notification from AI Consultant deploy system

If you see this, Telegram notifications are working!

\`$(date '+%Y-%m-%d %H:%M:%S %Z')\`"; then
    echo "✅ Test message sent to chat ${TELEGRAM_CHAT_ID}"
    return 0
  else
    echo "❌ Failed to send test message"
    return 1
  fi
}

# If called directly, run as CLI
if [ "${BASH_SOURCE[0]}" = "${0}" ]; then
  case "${1:-}" in
    --test|-t)
      shift
      tg_test
      ;;
    --send|-s)
      shift
      tg_send "$*"
      ;;
    --help|-h|"")
      cat <<EOF
Telegram notification CLI

Usage:
  source telegram-notify.sh          # as library
  telegram-notify.sh --test          # send test
  telegram-notify.sh --send "msg"    # send custom
  telegram-notify.sh --help          # this help

Environment:
  TELEGRAM_BOT_TOKEN   Bot token from @BotFather
  TELEGRAM_CHAT_ID     Target chat ID
  TELEGRAM_TOPIC_ID    (optional) Topic ID in supergroup
  TELEGRAM_PARSE_MODE  (optional) Markdown | HTML | MarkdownV2
  TELEGRAM_SILENT      (optional) true to send silently
EOF
      ;;
  esac
fi
