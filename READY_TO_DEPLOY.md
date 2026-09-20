# 🚀 READY TO DEPLOY — Final Action Plan

> **Status**: All code committed, pushed, validated. Server provisioning running on `csai02.srv.karazin.ua`.
> **Latest commit**: `f1bd456` — interactive Telegram bot + daily report
> **Base commit**: `54a30c8` — comprehensive Telegram notification system

---

## ✅ What's done locally (committed & pushed)

| # | Item | Commit | Status |
|---|------|--------|--------|
| 1 | All Dockerfile FROM/apt pinned (9 files) | `ad9f3c0` | ✓ |
| 2 | NVIDIA GPU support (11GB VRAM override) | `abbf258` | ✓ |
| 3 | Telegram core library (`telegram-notify.sh`) | `54a30c8` | ✓ |
| 4 | Telegram setup wizard | `54a30c8` | ✓ |
| 5 | Deploy-with-notify wrapper | `54a30c8` | ✓ |
| 6 | Health monitor (systemd, every 5 min) | `54a30c8` | ✓ |
| 7 | GitHub Actions deploy notification | `54a30c8` | ✓ |
| 8 | Daily report script (09:00 Kyiv) | `f1bd456` | ✓ |
| 9 | Interactive bot daemon (long-polling) | `f1bd456` | ✓ |
| 10 | Bot setup script + systemd units | `f1bd456` | ✓ |
| 11 | Makefile targets (11 new) | `54a30c8` + `f1bd456` | ✓ |
| 12 | `docs/TELEGRAM_NOTIFICATIONS.md` | `54a30c8` + `f1bd456` | ✓ |
| 13 | Critical bug fixes (embeddings, compose) | `06b27b9` | ✓ |
| 14 | CI workflow + community files | `03d4c41` | ✓ |
| 15 | Security scanning (gitleaks, trivy, etc) | `fb6c1fa`, `1a74346` | ✓ |
| 16 | Dependabot config | `4443aea` | ✓ |
| 17 | Pre-flight validator | `f645a2a` | ✓ |
| 18 | Full deployment runbook | `f645a2a` | ✓ |
| 19 | GPU 11GB guide | `abbf258` | ✓ |

**Total: 19 commits, ~3500 lines added since project start.**

---

## ⏳ What's running on the server NOW

```
ssh admin2@csai02.srv.karazin.ua
```

```bash
# Check if provision finished:
ps aux | grep -E 'provision|setup-|install-' | grep -v grep
```

**Expected: empty output** = finished. **Or PID shown** = still running.

**Remaining steps in provision** (~5-7 min):
- `setup-auto-updates.sh` — unattended-upgrades config (~30s)
- `install-docker.sh` — already installed, should skip (~10s)
- `setup-monitoring.sh` — Prometheus + Grafana + node_exporter (~2-3 min)
- `setup-backup-cron.sh` — daily backup cron job (~30s)

**Verify completion**:
```bash
systemctl is-active prometheus grafana-server ai-consultant-health.timer 2>&1
# All should be "active" (health.timer may be "inactive" if not yet set up — see step 3)
ls /etc/ai-consultant/  # Should contain: telegram.env (after step 3), grafana.env, etc.
```

---

## 🎯 Post-provision action plan (10 minutes)

### Step 1: Create Telegram bot (3 min)

1. Open Telegram, search **@BotFather**
2. Send `/newbot`
3. Choose name: `AI Consultant (Kharkiv)`
4. Choose username: `kharkiv_ai_consultant_bot` (must end in `bot`)
5. **Copy the token** (looks like `7123456789:AAH...xyz`)

### Step 2: Get your chat_id (30 sec)

1. Send **any message** to your new bot (e.g., "hello")
2. Open in browser:
   ```
   https://api.telegram.org/bot<TOKEN>/getUpdates
   ```
3. Find `"chat":{"id":123456789,...}` — **copy the number**

### Step 3: Configure server (2 min)

```bash
ssh admin2@csai02.srv.karazin.ua
sudo make notify-setup
```

**Paste when asked**:
- Bot token (from Step 1)
- Chat ID (from Step 2)

**Expected output**:
```
✓ Telegram bot configured successfully
✓ Token validated (bot: @kharkiv_ai_consultant_bot)
✓ Chat ID validated (user: Your Name)
✓ Test message sent — check Telegram
```

### Step 4: Install health monitor (30 sec)

```bash
sudo make notify-monitor
```

**Expected**: systemd timer enabled, will check every 5 min.

### Step 5: Install interactive bot + daily report (1 min)

```bash
sudo make bot-install
```

**Expected**:
- `ai-consultant-bot.service` started
- `ai-consultant-daily-report.timer` enabled
- **Send `/start` in Telegram** to test

### Step 6: Verify bot works (1 min)

Send in Telegram:
- `/help` — should list all commands
- `/status` — should show "0/18 services" (none deployed yet, that's normal)
- `/metrics` — should show GPU/Disk/Memory

### Step 7: Configure GitHub Actions secrets (2 min, optional but recommended)

Go to: https://github.com/sergiyburchenko-dotcom/ai-consultant/settings/secrets/actions

Add:
- `TELEGRAM_BOT_TOKEN` = same token from Step 1
- `TELEGRAM_CHAT_ID` = same chat_id from Step 2
- `VPS_HOST` = `csai02.srv.karazin.ua`
- `VPS_USER` = `admin2`
- `VPS_SSH_KEY` = contents of `~/.ssh/id_ed25519` (your local private key)

Now every `git push` to main will:
- Build all images
- Deploy via SSH
- Send Telegram notification with results

---

## 🚀 First deploy (5-15 min depending on bandwidth)

```bash
ssh admin2@csai02.srv.karazin.ua
cd /opt/ai-consultant
sudo make deploy-11gb-notify
```

**What happens**:
1. 📱 Telegram: "🚀 Deploy started: ai-consultant stack"
2. 🐳 Docker Compose pulls/builds all 18 services
3. 🤖 Ollama pulls `llama3.1:8b-instruct-q4_K_M` (~4.7GB) + `bge-m3` (~600MB)
4. 🗄 PostgreSQL runs migrations
5. 🏥 All health checks pass
6. 📱 Telegram: "✅ Deploy successful" + service count + duration
   - **OR** ❌ "Deploy failed" + error log

**Verify**:
```bash
# Check all services healthy
sudo docker compose -f docker-compose.yml -f docker-compose.gpu-11gb.yml ps
# All 18 services should be "Up (healthy)"

# Test frontend
curl -I http://localhost:3000
# Should return 200 OK

# Send /status in Telegram
/services
# Should show 18/18 healthy
```

---

## 🔧 Optional improvements (do later)

### Fix fail2ban nginx warnings (1 min)

```bash
sudo apt install -y fail2ban-filter-extra
sudo systemctl restart fail2ban
```

### Generate `frontend/package-lock.json` (5 min)

```bash
cd C:\Code\Agent_consultant\frontend
npm install  # Creates package-lock.json
cd ..
git add frontend/package-lock.json
git commit -m "chore(frontend): generate package-lock.json for reproducible builds"
git push
```

### Create test data (10 min)

Create `data/kb/01-faq-general.md` with 10-20 common questions, then:
```bash
cd /opt/ai-consultant
sudo make ingest-kb
```

### Enable HTTPS (30 min)

```bash
ssh admin2@csai02.srv.karazin.ua
cd /opt/ai-consultant
sudo make setup-ssl
# Provide domain (e.g., ai.karazin.ua) when asked
```

---

## 📊 Daily report preview

Every morning at 09:00 (Kyiv) you'll receive:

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

---

## 🆘 Troubleshooting

| Issue | Fix |
|-------|-----|
| Bot doesn't respond | `sudo systemctl status ai-consultant-bot` + `make bot-logs` |
| Daily report not arriving | `systemctl list-timers ai-consultant-daily-report` |
| Health monitor spam | `sudo rm /var/lib/ai-consultant/health-state` (reset cooldown) |
| Deploy fails | `sudo cat /tmp/deploy-*.log` (last 100 lines) |
| Port 3000 not accessible | `sudo ufw status` (should allow 3000) |
| Out of VRAM | `docker stats` — see which container. Reduce `OLLAMA_NUM_PARALLEL=1` |

---

## 📞 Support

- **Docs**: `docs/TELEGRAM_NOTIFICATIONS.md` (full guide)
- **Runbook**: `docs/DEPLOYMENT_RUNBOOK.md` (deployment guide)
- **GPU guide**: `docs/GPU_11GB.md` (11GB optimization)
- **Repo**: https://github.com/sergiyburchenko-dotcom/ai-consultant

---

**🎉 Everything is ready. Just need to:**
1. Wait for provision to finish (~5-7 min)
2. Create Telegram bot (3 min)
3. `sudo make notify-setup && sudo make bot-install` (3 min)
4. `sudo make deploy-11gb-notify` (5-15 min)
5. Enjoy! 🚀
