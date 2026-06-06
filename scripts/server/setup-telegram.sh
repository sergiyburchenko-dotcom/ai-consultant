#!/usr/bin/env bash
# Interactive Telegram bot setup wizard
#
# Walks you through:
# 1. Creating a bot via @BotFather (instructions)
# 2. Getting your chat ID
# 3. Testing the connection
# 4. Saving credentials to /etc/ai-consultant/telegram.env
# 5. Setting up systemd health monitor (optional)
#
# Usage: sudo bash scripts/server/setup-telegram.sh

set -uo pipefail

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
BLUE='\033[0;34m'
NC='\033[0m'

CREDS_FILE="/etc/ai-consultant/telegram.env"

# ============================================
# Pre-checks
# ============================================
if [ "$(id -u)" -ne 0 ]; then
  echo -e "${RED}Must run as root. Use: sudo $0${NC}"
  exit 1
fi

if ! command -v jq &>/dev/null; then
  echo -e "${YELLOW}Installing jq...${NC}"
  apt-get update -qq && apt-get install -y -qq jq
fi

mkdir -p /etc/ai-consultant
chmod 700 /etc/ai-consultant

# ============================================
# Header
# ============================================
clear
cat <<'EOF'
╔══════════════════════════════════════════════════════════╗
║                                                          ║
║        AI Consultant — Telegram Notifications            ║
║                                                          ║
║  Get notifications when deploy completes, services       ║
║  go down, or healthchecks fail.                          ║
║                                                          ║
╚══════════════════════════════════════════════════════════╝
EOF
echo ""

# ============================================
# Step 1: Bot token
# ============================================
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${GREEN}Step 1: Create a Telegram bot${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""
echo "1. Open Telegram, search for:  @BotFather"
echo "2. Send:  /newbot"
echo "3. Choose a name:  AI Consultant Notifier"
echo "4. Choose a username:  ai_consultant_xyz_bot (must end with 'bot')"
echo "5. BotFather will give you a token like:"
echo "   1234567890:AAHxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"
echo ""
read -rp "Paste your bot token here: " BOT_TOKEN
echo ""

if [ -z "$BOT_TOKEN" ]; then
  echo -e "${RED}No token provided. Aborting.${NC}"
  exit 1
fi

# Validate token format
if ! [[ "$BOT_TOKEN" =~ ^[0-9]+:[A-Za-z0-9_-]+$ ]]; then
  echo -e "${RED}Token format looks wrong. Should be: <numbers>:<alphanumeric>${NC}"
  echo "Example: 1234567890:AAHxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"
  exit 1
fi

# Test token
echo -e "${YELLOW}Testing bot token...${NC}"
BOT_INFO=$(curl -s "https://api.telegram.org/bot${BOT_TOKEN}/getMe" 2>/dev/null)
if echo "$BOT_INFO" | jq -e '.ok == true' >/dev/null 2>&1; then
  BOT_NAME=$(echo "$BOT_INFO" | jq -r '.result.username')
  echo -e "${GREEN}✅ Bot valid: @${BOT_NAME}${NC}"
else
  echo -e "${RED}❌ Bot token invalid. Check and try again.${NC}"
  echo "Response: $BOT_INFO"
  exit 1
fi

# ============================================
# Step 2: Get chat ID
# ============================================
echo ""
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${GREEN}Step 2: Get your chat ID${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""
echo "1. Open Telegram, search for your bot:  @${BOT_NAME}"
echo "2. Click START (or send /start)"
echo "3. Wait 2-3 seconds, then press ENTER here"
echo ""
read -rp "Press ENTER after sending /start to your bot..."

echo ""
echo -e "${YELLOW}Fetching your chat ID...${NC}"

# Get updates (last 5 messages)
UPDATES=$(curl -s "https://api.telegram.org/bot${BOT_TOKEN}/getUpdates?limit=5&timeout=5" 2>/dev/null)
CHAT_ID=$(echo "$UPDATES" | jq -r '.result[0].message.chat.id // .result[0].my_chat_member.chat.id // empty' 2>/dev/null)

if [ -z "$CHAT_ID" ] || [ "$CHAT_ID" = "null" ]; then
  echo -e "${YELLOW}Couldn't auto-detect chat ID. Please enter it manually:${NC}"
  echo ""
  echo "To find your chat ID:"
  echo "  1. Send a message to @userinfobot"
  echo "  2. It will reply with your numeric ID"
  echo "  3. Or check the URL below in your browser (replace TOKEN):"
  echo "     https://api.telegram.org/bot${BOT_TOKEN}/getUpdates"
  echo ""
  read -rp "Enter your chat ID (numeric): " CHAT_ID
  echo ""

  if ! [[ "$CHAT_ID" =~ ^-?[0-9]+$ ]]; then
    echo -e "${RED}Invalid chat ID. Must be a number.${NC}"
    exit 1
  fi
fi

echo -e "${GREEN}✅ Chat ID: ${CHAT_ID}${NC}"

# ============================================
# Step 3: Optional topic
# ============================================
echo ""
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${GREEN}Step 3: Topic in supergroup (optional)${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""
echo "If you want notifications in a specific topic in a supergroup:"
echo "  1. Create a topic in your group"
echo "  2. Right-click → Copy Topic ID"
echo "  3. Paste here (or press ENTER to skip)"
echo ""
read -rp "Topic ID (or ENTER to skip): " TOPIC_ID
echo ""

# ============================================
# Step 4: Save credentials
# ============================================
echo -e "${YELLOW}Saving credentials to ${CREDS_FILE}...${NC}"

cat > "$CREDS_FILE" <<EOF
# Telegram bot credentials for AI Consultant
# Generated by setup-telegram.sh on $(date)
# DO NOT COMMIT THIS FILE TO GIT
TELEGRAM_BOT_TOKEN=${BOT_TOKEN}
TELEGRAM_CHAT_ID=${CHAT_ID}
TELEGRAM_TOPIC_ID=${TOPIC_ID}
TELEGRAM_PARSE_MODE=Markdown
TELEGRAM_SILENT=false
EOF

chmod 600 "$CREDS_FILE"
echo -e "${GREEN}✅ Saved${NC}"

# ============================================
# Step 5: Test connection
# ============================================
echo ""
echo -e "${YELLOW}Sending test message to your Telegram...${NC}"

set -a
source "$CREDS_FILE"
set +a

source "$(dirname "$0")/telegram-notify.sh"
if tg_test; then
  echo ""
  echo -e "${GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
  echo -e "${GREEN}  ✅ Setup complete!${NC}"
  echo -e "${GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
  echo ""
  echo "Configuration saved to:  ${CREDS_FILE}"
  echo "Bot:                      @${BOT_NAME}"
  echo "Chat ID:                  ${CHAT_ID}"
  [ -n "$TOPIC_ID" ] && echo "Topic ID:                 ${TOPIC_ID}"
  echo ""
  echo "Deploy scripts will now auto-detect these credentials."
  echo ""
  echo "Next steps:"
  echo "  cd /opt/ai-consultant"
  echo "  sudo make deploy-11gb   # You'll get a Telegram msg"
  echo ""
  echo "Optional: enable systemd health monitor (notifies if services crash):"
  echo "  sudo bash scripts/server/setup-telegram-monitor.sh"
  echo ""
else
  echo ""
  echo -e "${RED}Test failed. Check your bot and try again.${NC}"
  echo ""
  echo "Troubleshooting:"
  echo "  1. Make sure you sent /start to @${BOT_NAME}"
  echo "  2. Open: https://api.telegram.org/bot${BOT_TOKEN}/getUpdates"
  echo "  3. Verify chat_id is correct"
  exit 1
fi
