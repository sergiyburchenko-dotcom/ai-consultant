#!/bin/bash
# Automated backup script for AI Consultant
# Backs up: PostgreSQL, ChromaDB, VRM files, configs
# Run via cron: 0 2 * * * /opt/ai-consultant/scripts/backup.sh >> /opt/ai-consultant/backups/backup.log 2>&1

set -euo pipefail

BACKUP_DIR="/opt/ai-consultant/backups"
DATE=$(date +%Y%m%d_%H%M%S)
RETENTION_DAYS=30

mkdir -p "${BACKUP_DIR}/postgres"
mkdir -p "${BACKUP_DIR}/chromadb"
mkdir -p "${BACKUP_DIR}/vrm"
mkdir -p "${BACKUP_DIR}/config"

echo "=== Backup started: $(date) ==="

# 1. PostgreSQL backup
echo "[1/4] PostgreSQL..."
docker exec ai-consultant-postgres pg_dump -U consultant consultant | \
    gzip > "${BACKUP_DIR}/postgres/consultant_${DATE}.sql.gz"
echo "  PostgreSQL: $(ls -lh ${BACKUP_DIR}/postgres/consultant_${DATE}.sql.gz | awk '{print $5}')"

# 2. ChromaDB backup
echo "[2/4] ChromaDB..."
docker cp ai-consultant-chromadb:/chroma/chroma/chroma.sqlite3 \
    "${BACKUP_DIR}/chromadb/chroma_${DATE}.sqlite3" 2>/dev/null || echo "  ChromaDB: copy failed (non-critical)"

# 3. VRM files backup (P8-S2: rm+recreate — docker cp nests unpredictably
# when DST exists, which left empty vrm/vrm/ dirs in cron runs)
echo "[3/4] VRM files..."
rm -rf "${BACKUP_DIR}/vrm"
mkdir -p "${BACKUP_DIR}/vrm"
docker cp ai-consultant-avatar:/app/assets/vrm "${BACKUP_DIR}/vrm/" 2>/dev/null || echo "  VRM: copy failed"

# 4. Config backup
echo "[4/4] Config files..."
cp /opt/ai-consultant/docker-compose.yml "${BACKUP_DIR}/config/docker-compose_${DATE}.yml"
cp /opt/ai-consultant/.env "${BACKUP_DIR}/config/env_${DATE}" 2>/dev/null || true
cp /opt/ai-consultant/nginx/nginx.conf "${BACKUP_DIR}/config/nginx_${DATE}.conf"
cp /opt/ai-consultant/monitoring/prometheus.yml "${BACKUP_DIR}/config/prometheus_${DATE}.yml"
chmod 600 "${BACKUP_DIR}"/config/env_* 2>/dev/null || true  # P8-S2: secrets in backups

# 5. Cleanup old backups (P8-S2: exclude rolling VRM copy — container file
# mtimes are months old, age-based find would delete the fresh copy)
echo "Cleaning up backups older than ${RETENTION_DAYS} days..."
find "${BACKUP_DIR}" -type f -mtime +${RETENTION_DAYS} -not -path "${BACKUP_DIR}/vrm/*" -delete 2>/dev/null || true

# 6. Summary
echo ""
echo "=== Backup completed: $(date) ==="
echo "Total backup size: $(du -sh ${BACKUP_DIR} | awk '{print $1}')"
