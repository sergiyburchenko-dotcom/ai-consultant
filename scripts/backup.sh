#!/bin/bash
# scripts/backup.sh
# Backup всіх критичних даних

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

BACKUP_BASE="/backups/ai-consultant"
BACKUP_DIR="$BACKUP_BASE/$(date +%Y%m%d_%H%M%S)"
mkdir -p "$BACKUP_DIR"

echo "======================================"
echo "  AI Avatar Consultant - Backup"
echo "======================================"
echo ""
echo "Backup directory: $BACKUP_DIR"
echo ""

# ============================================
# 1. Ollama Models
# ============================================
echo "→ Backing up Ollama models..."
docker run --rm \
    -v ollama-data:/source:ro \
    -v "$BACKUP_DIR":/backup \
    alpine tar czf /backup/ollama-data.tar.gz -C /source . 2>/dev/null || \
    echo "  ⚠ Skipped (volume not found)"

# ============================================
# 2. ChromaDB
# ============================================
echo "→ Backing up ChromaDB..."
docker run --rm \
    -v chromadb-data:/source:ro \
    -v "$BACKUP_DIR":/backup \
    alpine tar czf /backup/chromadb-data.tar.gz -C /source . 2>/dev/null || \
    echo "  ⚠ Skipped (volume not found)"

# ============================================
# 3. PostgreSQL
# ============================================
echo "→ Backing up PostgreSQL..."
docker compose exec -T postgres pg_dump -U consultant -d consultant 2>/dev/null > \
    "$BACKUP_DIR/postgres-dump.sql" || echo "  ⚠ Skipped (postgres not running)"

# Compress SQL dump
if [ -f "$BACKUP_DIR/postgres-dump.sql" ]; then
    gzip "$BACKUP_DIR/postgres-dump.sql"
fi

# ============================================
# 4. Redis
# ============================================
echo "→ Backing up Redis..."
docker compose exec -T redis redis-cli BGSAVE 2>/dev/null || true
sleep 2
docker run --rm \
    -v redis-data:/source:ro \
    -v "$BACKUP_DIR":/backup \
    alpine cp /source/dump.rdb /backup/redis-dump.rdb 2>/dev/null || \
    echo "  ⚠ Skipped (redis dump not found)"

# ============================================
# 5. Knowledge Base Markdown files
# ============================================
echo "→ Backing up Knowledge Base data..."
if [ -d "$PROJECT_DIR/knowledge/data" ]; then
    tar czf "$BACKUP_DIR/knowledge-data.tar.gz" -C "$PROJECT_DIR/knowledge" data/ 2>/dev/null
else
    echo "  ⚠ Skipped (knowledge/data not found)"
fi

# ============================================
# 6. Avatar Models
# ============================================
echo "→ Backing up Avatar models..."
docker run --rm \
    -v avatar-models:/source:ro \
    -v "$BACKUP_DIR":/backup \
    alpine tar czf /backup/avatar-models.tar.gz -C /source . 2>/dev/null || \
    echo "  ⚠ Skipped (volume not found)"

# ============================================
# 7. Configuration files
# ============================================
echo "→ Backing up configuration..."
cp "$PROJECT_DIR/.env" "$BACKUP_DIR/env-backup" 2>/dev/null || true
cp "$PROJECT_DIR/docker-compose.yml" "$BACKUP_DIR/" 2>/dev/null || true
cp -r "$PROJECT_DIR/nginx/" "$BACKUP_DIR/nginx-config/" 2>/dev/null || true
cp -r "$PROJECT_DIR/monitoring/" "$BACKUP_DIR/monitoring-config/" 2>/dev/null || true

# ============================================
# 8. Create backup metadata
# ============================================
cat > "$BACKUP_DIR/backup-info.txt" <<EOF
AI Avatar Consultant - Backup
==============================

Date: $(date)
Hostname: $(hostname)
Docker Compose Project: $(docker compose ls --format json 2>/dev/null | grep -o '"Name":"[^"]*"' | head -1 || echo "N/A")

Contents:
- ollama-data.tar.gz: Ollama LLM models
- chromadb-data.tar.gz: Vector database
- postgres-dump.sql.gz: PostgreSQL database
- redis-dump.rdb: Redis cache
- knowledge-data.tar.gz: Knowledge base markdown files
- avatar-models.tar.gz: LivePortrait models
- Configuration files: .env, docker-compose.yml, nginx, monitoring

Restore:
- Use 'make restore' to restore from latest backup
- Or manually extract specific archives
EOF

# ============================================
# 9. Cleanup old backups (keep last 10)
# ============================================
echo ""
echo "→ Cleaning up old backups (keeping last 10)..."
cd "$BACKUP_BASE"
ls -dt */ 2>/dev/null | tail -n +11 | xargs -r rm -rf
echo ""

# ============================================
# 10. Show backup size
# ============================================
BACKUP_SIZE=$(du -sh "$BACKUP_DIR" | cut -f1)
echo "======================================"
echo "  ✓ Backup Complete!"
echo "======================================"
echo ""
echo "Location: $BACKUP_DIR"
echo "Size:     $BACKUP_SIZE"
echo ""
