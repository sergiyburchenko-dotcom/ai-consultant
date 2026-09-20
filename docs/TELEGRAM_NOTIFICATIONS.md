# Telegram Notifications

Get real-time notifications in Telegram when:
- 🚀 Deploy starts/finishes/fails
- 🐳 Services crash or become unhealthy
- 📊 Health check failures (every 5 min)

## Quick Setup

### 1. Create a Telegram bot

1. Open Telegram, search for **@BotFather**
2. Send `/newbot`
3. Name: `AI Consultant Notifier`
4. Username: `ai_consultant_xyz_bot` (must end with `bot`)
5. **Copy the token** (e.g., `1234567890:AAHxxx...`)

### 2. Get your chat ID

1. Search for your bot in Telegram: `@ai_consultant_xyz_bot`
2. Click **START** (or send `/start`)
3. Open in browser: `https://api.telegram.org/bot<TOKEN>/getUpdates`
4. Find your chat ID (e.g., `987654321`)

### 3. Run setup wizard on the server

```bash
ssh admin2@csai02.srv.karazin.ua
cd /opt/ai-consultant
sudo make notify-setup
```

Follow the prompts, paste the token, chat ID is auto-detected.

### 4. Test

```bash
sudo make notify-test
```

You should receive a test message in Telegram.

## Deploy with notifications

```bash
# Use the notify variants
sudo make deploy-11gb-notify    # 11GB GPU profile
sudo make deploy-24gb-notify    # 24GB GPU profile
sudo make deploy-notify         # default profile

# Or wrap any command
sudo bash scripts/server/deploy-with-notify.sh "make deploy-11gb"
```

You'll receive:
- 🚀 At start: command, server, time
- ✅ At success: duration, services up, URL
- ❌ At failure: error stage, log path

## Health monitor (continuous)

Get notified if any service crashes:

```bash
sudo make notify-monitor
```

This installs:
- `/usr/local/bin/ai-consultant-health-monitor` — health check script
- `ai-consultant-health.service` — systemd service
- `ai-consultant-health.timer` — runs every 5 minutes

Features:
- ✅ Cooldown: 30 min between same alerts (no spam)
- ✅ Auto-recovers: clears state when all healthy
- ✅ Detailed: lists each failed service with state

**Test it manually:**
```bash
sudo systemctl start ai-consultant-health.service
sudo journalctl -u ai-consultant-health.service -f
```

**Disable:**
```bash
sudo systemctl disable --now ai-consultant-health.timer
```

## GitHub Actions notifications

Add secrets to your GitHub repo:

1. Settings → Secrets and variables → Actions → New repository secret
2. `TELEGRAM_BOT_TOKEN` — same bot token
3. `TELEGRAM_CHAT_ID` — your chat ID (or channel ID with `-` prefix for groups)

The `deploy.yml` workflow will auto-notify on every image build.

**For channels:**
- Add bot to channel as admin
- Channel chat ID starts with `-100` (e.g., `-1001234567890`)

## Manual notifications

Source the library in your own scripts:

```bash
source /opt/ai-consultant/scripts/server/telegram-notify.sh

# Simple
tg_send "Hello *world*"

# Helpers
tg_info    "Info message"
tg_success "Operation completed"
tg_warn    "Deprecated API used"
tg_error   "Disk full"

# Structured
tg_message "Title" "Body text" "success"

# Deploy reports
tg_deploy_report "success" "5m 30s" "18" "18" "31.128.183.2"
tg_deploy_report "failure" "2m 10s" "5"  "18" "31.128.183.2" "ssh ... cat log"
```

## File locations

| File | Purpose |
|------|---------|
| `/etc/ai-consultant/telegram.env` | Bot credentials (chmod 600) |
| `/usr/local/bin/ai-consultant-health-monitor` | Health check script |
| `/var/lib/ai-consultant/health-state` | Alert cooldown state |
| `/etc/systemd/system/ai-consultant-health.{service,timer}` | systemd unit |

## Security

- Credentials stored in `/etc/ai-consultant/telegram.env` with mode 600
- Listed in `.gitignore` — never committed
- `setup-telegram.sh` requires `sudo` (root only)
- Health monitor runs as `root` (needs to access Docker)

## Troubleshooting

### "Test message failed"

```bash
# Check credentials
sudo cat /etc/ai-consultant/telegram.env

# Verify bot is reachable
curl -s "https://api.telegram.org/bot<TOKEN>/getMe"

# Re-test
sudo -E bash scripts/server/telegram-notify.sh --test
```

### Health monitor not alerting

```bash
# Check if timer is active
systemctl list-timers ai-consultant-health

# Run check manually
sudo systemctl start ai-consultant-health.service
sudo journalctl -u ai-consultant-health.service -n 50
```

### Disable temporarily

```bash
# Add to /etc/ai-consultant/telegram.env:
NOTIFY_DISABLED=true

# Or rename credentials file
sudo mv /etc/ai-consultant/telegram.env{,.disabled}
```

## Interactive Bot (commands)

Install an interactive bot that responds to commands:

```bash
sudo make bot-install
```

This installs two systemd services:
- `ai-consultant-bot.service` — long-running bot daemon (long-polling)
- `ai-consultant-daily-report.timer` — daily report at 09:00 Kyiv

### Available commands

| Command | Description |
|---------|-------------|
| `/start` | Welcome message |
| `/help` | List all commands |
| `/status` | Quick health check (services up/down) |
| `/services` | Full list of services with state |
| `/metrics` | GPU VRAM, disk, memory |
| `/logs <service>` | Last 50 log lines for a service |
| `/restart <service>` | Restart a service (with confirmation) |
| `/deploy` | Trigger full deploy (with confirmation) |
| `/metrics` | System metrics |

### Examples (send in Telegram)

```
/status
/services
/logs avatar-service
/restart orchestrator
/metrics
```

### Daily report

Every morning at 09:00 (Kyiv time) you receive:

```
🌅 AI Consultant — Daily Report
📅 2026-06-07 09:00 (EEST)

🟢 Services: 18/18 healthy

🟢 GPU: NVIDIA GeForce RTX 2080 Ti
  • VRAM: 4234/11264 MB (38%)
  • Util: 12%, Temp: 41°C

🟢 Disk: 234/843 GB (28% used, 609 GB free)
  • Docker: 47.2 GB

🟢 Memory: 67/125 GB (54% used)

📊 Last 24 hours:
  • 🟢 OOM events: 0
  • 🟢 Container restarts: 0
  • 🟢 Health check failures: 0
  • 🚀 Last commit: 3h ago

🌐 URL: http://31.128.183.2:3000
```

### Bot management

```bash
make bot-status         # Is bot running?
make bot-logs           # View logs
make bot-stop           # Stop bot
make bot-start          # Start bot
make daily-report       # Send report now (test)
make daily-report-logs  # View report logs
```

### Security

- Bot only responds to `TELEGRAM_CHAT_ID` from `/etc/ai-consultant/telegram.env`
- Unauthorized users get a polite "⛔ Unauthorized" message
- `/restart` requires two-step confirmation (prevents accidental restarts)
- Bot daemon runs as `root` (needs Docker access)

