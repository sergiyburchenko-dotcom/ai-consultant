#!/bin/bash
# scripts/restore.sh
# Відновлення з backup

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

BACKUP_BASE="/opt/ai-consultant/backups"

# Перевірити чи існує backup директорія
if [ ! -d "$BACKUP_BASE" ]; then
    echo "❌ Backup directory not found: $BACKUP_BASE"
    exit 1
fi

# Список доступних backups
echo "======================================"
echo "  Available Backups"
echo "======================================"
echo ""

BACKUPS=($(ls -dt "$BACKUP_BASE"/*/ 2>/dev/null))

if [ ${#BACKUPS[@]} -eq 0 ]; then
    echo "❌ No backups found in $BACKUP_BASE"
    exit 1
fi

for i in "${!BACKUPS[@]}"; do
    SIZE=$(du -sh "${BACKUPS[$i]}" | cut -f1)
    DATE=$(basename "${BACKUPS[$i]}")
    echo "  [$i] $DATE ($SIZE)"
done

echo ""
read -p "Select backup to restore [0]: " SELECTION
SELECTION=${SELECTION:-0}

BACKUP_DIR="${BACKUPS[$SELECTION]}"

if [ ! -d "$BACKUP_DIR" ]; then
    echo "❌ Invalid selection"
    exit 1
fi

echo ""
echo "======================================"
echo "  Restore from: $(basename $BACKUP_DIR)"
echo "======================================"
echo ""
echo "⚠ WARNING: This will OVERWRITE current data!"
read -p "Are you sure? [y/N] " -n 1 -r
echo ""

if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo "Cancelled."
    exit 0
fi

# ============================================
# Stop services
# ============================================
echo ""
echo "→ Stopping services..."
cd "$PROJECT_DIR"
docker compose down

# ============================================
# 1. Restore Ollama
# ============================================
if [ -f "$BACKUP_DIR/ollama-data.tar.gz" ]; then
    echo "→ Restoring Ollama models..."
    docker run --rm \
        -v ollama-data:/target \
        -v "$BACKUP_DIR":/backup \
        alpine sh -c "rm -rf /target/* && tar xzf /backup/ollama-data.tar.gz -C /target"
fi

# ============================================
# 2. Restore ChromaDB
# ============================================
if [ -f "$BACKUP_DIR/chromadb-data.tar.gz" ]; then
    echo "→ Restoring ChromaDB..."
    docker run --rm \
        -v chromadb-data:/target \
        -v "$BACKUP_DIR":/backup \
        alpine sh -c "rm -rf /target/* && tar xzf /backup/chromadb-data.tar.gz -C /target"
fi

# ============================================
# 3. Restore PostgreSQL
# ============================================
if [ -f "$BACKUP_DIR/postgres-dump.sql.gz" ]; then
    echo "→ Restoring PostgreSQL..."
    docker compose up -d postgres
    sleep 10
    gunzip -c "$BACKUP_DIR/postgres-dump.sql.gz" | \
        docker compose exec -T postgres psql -U consultant -d consultant
fi

# ============================================
# 4. Restore Redis
# ============================================
if [ -f "$BACKUP_DIR/redis-dump.rdb" ]; then
    echo "→ Restoring Redis..."
    docker run --rm \
        -v redis-data:/target \
        -v "$BACKUP_DIR":/backup \
        alpine cp /backup/redis-dump.rdb /target/dump.rdb
fi

# ============================================
# 5. Restore Knowledge Base
# ============================================
if [ -f "$BACKUP_DIR/knowledge-data.tar.gz" ]; then
    echo "→ Restoring Knowledge Base..."
    rm -rf "$PROJECT_DIR/knowledge/data"
    tar xzf "$BACKUP_DIR/knowledge-data.tar.gz" -C "$PROJECT_DIR/knowledge/"
fi

# ============================================
# 6. Restore Avatar Models
# ============================================
if [ -f "$BACKUP_DIR/avatar-models.tar.gz" ]; then
    echo "→ Restoring Avatar models..."
    docker run --rm \
        -v avatar-models:/target \
        -v "$BACKUP_DIR":/backup \
        alpine sh -c "rm -rf /target/* && tar xzf /backup/avatar-models.tar.gz -C /target"
fi

# ============================================
# 7. Restore Config
# ============================================
if [ -f "$BACKUP_DIR/env-backup" ]; then
    echo "→ Restoring .env..."
    cp "$BACKUP_DIR/env-backup" "$PROJECT_DIR/.env"
fi

# ============================================
# Start services
# ============================================
echo ""
echo "→ Starting services..."
docker compose up -d

echo ""
echo "======================================"
echo "  ✓ Restore Complete!"
echo "======================================"
echo ""
sleep 10
cd "$PROJECT_DIR" && make status
