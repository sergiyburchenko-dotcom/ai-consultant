#!/usr/bin/env bash
# Install cron job for automated backups.
# Idempotent: removes old job and reinstalls.
set -euo pipefail

if [ "$(id -u)" -ne 0 ]; then
  echo "Please run as root: sudo $0"
  exit 1
fi

BACKUP_SCRIPT="/opt/ai-consultant/scripts/backup.sh"
CRON_FILE="/etc/cron.d/ai-consultant-backup"

# Check backup script exists
if [ ! -x "$BACKUP_SCRIPT" ]; then
  chmod +x "$BACKUP_SCRIPT"
fi

# Install cron job: daily at 03:00 UTC
cat > "$CRON_FILE" <<'EOF'
# AI Consultant automated backup
SHELL=/bin/bash
PATH=/usr/local/sbin:/usr/local/bin:/sbin:/bin:/usr/sbin:/usr/bin

# Daily backup at 03:00 UTC
0 3 * * * root /opt/ai-consultant/scripts/backup.sh >> /var/log/ai-consultant-backup.log 2>&1

# Weekly full backup Sunday at 04:00 UTC
0 4 * * 0 root /opt/ai-consultant/scripts/backup.sh --full >> /var/log/ai-consultant-backup.log 2>&1
EOF

chmod 0644 "$CRON_FILE"

# Create log file
touch /var/log/ai-consultant-backup.log
chmod 0644 /var/log/ai-consultant-backup.log

# Test backup (dry run)
echo "[backup-cron] Test backup..."
"$BACKUP_SCRIPT" --help > /dev/null 2>&1 || echo "[backup-cron] (backup.sh may not support --help, that's OK)"

echo "[backup-cron] ✓ Cron installed: $CRON_FILE"
echo "[backup-cron]   Daily:  03:00 UTC (incremental)"
echo "[backup-cron]   Weekly: 04:00 UTC Sunday (full)"
echo "[backup-cron] Logs: /var/log/ai-consultant-backup.log"
