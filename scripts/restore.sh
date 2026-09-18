#!/bin/bash
# scripts/restore.sh — restore from backup.sh artifacts (P8-S2 rewrite).
# Layout produced by backup.sh:
#   backups/postgres/consultant_<date>.sql.gz
#   backups/chromadb/chroma_<date>.sqlite3
#   backups/vrm/vrm/                      (latest VRM copy)
#   backups/config/{docker-compose,env,nginx,prometheus}_<date>.*
#
# Modes:
#   restore.sh --check-only [--date TS]   validate artifacts, zero prod impact
#   restore.sh --apply [--date TS] --yes  FULL destructive restore (stops stack)
set -euo pipefail

BACKUP_BASE="/opt/ai-consultant/backups"
MODE="check-only"
DATE=""
ASSUME_YES="no"

while [ $# -gt 0 ]; do
    case "$1" in
        --check-only) MODE="check-only"; shift ;;
        --apply) MODE="apply"; shift ;;
        --date) DATE="$2"; shift 2 ;;
        --yes) ASSUME_YES="yes"; shift ;;
        *) echo "Unknown arg: $1"; exit 2 ;;
    esac
done

if [ ! -d "$BACKUP_BASE" ]; then
    echo "FAIL: backup dir not found: $BACKUP_BASE"
    exit 1
fi

# Pick latest (or requested) artifacts
if [ -z "$DATE" ]; then
    PG_DUMP=$(ls -t "$BACKUP_BASE"/postgres/consultant_*.sql.gz 2>/dev/null | head -1)
    CHROMA_DB=$(ls -t "$BACKUP_BASE"/chromadb/chroma_*.sqlite3 2>/dev/null | head -1)
else
    PG_DUMP="$BACKUP_BASE/postgres/consultant_${DATE}.sql.gz"
    CHROMA_DB="$BACKUP_BASE/chromadb/chroma_${DATE}.sqlite3"
fi

FAIL=0

# 1. Postgres dump: gzip integrity + restore into SCRATCH container
echo "=== [1/4] postgres dump ==="
if [ -f "${PG_DUMP:-}" ]; then
    echo "artifact: $PG_DUMP ($(du -h "$PG_DUMP" | cut -f1))"
    gunzip -t "$PG_DUMP" && echo "gzip: OK"
    echo "scratch restore test..."
    SCRATCH="restore-test-$$"
    docker run -d --name "$SCRATCH" -e POSTGRES_PASSWORD=test \
        postgres:15-alpine >/dev/null
    sleep 8
    if gunzip -c "$PG_DUMP" | docker exec -i "$SCRATCH" \
        psql -U postgres -d postgres -q -f - >/tmp/restore_test.log 2>&1; then
        TABLES=$(docker exec "$SCRATCH" psql -U postgres -d postgres -tAc \
            "SELECT count(*) FROM information_schema.tables WHERE table_schema='public';" 2>/dev/null)
        echo "scratch restore: OK (public tables: $TABLES)"
    else
        echo "scratch restore: FAILED (see /tmp/restore_test.log)"
        FAIL=1
    fi
    docker rm -f "$SCRATCH" >/dev/null
else
    echo "FAIL: no postgres dump found"
    FAIL=1
fi

# 2. ChromaDB sqlite integrity (host-side copy, prod untouched)
echo "=== [2/4] chromadb snapshot ==="
if [ -f "${CHROMA_DB:-}" ]; then
    echo "artifact: $CHROMA_DB ($(du -h "$CHROMA_DB" | cut -f1))"
    cp "$CHROMA_DB" /tmp/chroma_check.sqlite3
    if python3 -c "import sqlite3; print(sqlite3.connect('/tmp/chroma_check.sqlite3').execute('PRAGMA integrity_check').fetchone()[0])" | grep -q "^ok$"; then
        echo "sqlite integrity: OK"
    else
        echo "sqlite integrity: FAILED"
        FAIL=1
    fi
    rm -f /tmp/chroma_check.sqlite3
else
    echo "FAIL: no chromadb snapshot found"
    FAIL=1
fi

# 3. VRM copy present
echo "=== [3/4] vrm copy ==="
if [ -d "$BACKUP_BASE/vrm/vrm" ] && [ "$(ls -A "$BACKUP_BASE/vrm/vrm" 2>/dev/null)" ]; then
    echo "vrm files: $(ls "$BACKUP_BASE/vrm/vrm" | wc -l) ($(du -sh "$BACKUP_BASE/vrm" | cut -f1))"
else
    echo "FAIL: vrm copy missing/empty"
    FAIL=1
fi

# 4. Config snapshots present
echo "=== [4/4] config snapshots ==="
for kind in docker-compose env nginx prometheus; do
    latest=$(ls -t "$BACKUP_BASE"/config/${kind}_* 2>/dev/null | head -1)
    if [ -n "$latest" ]; then
        echo "$kind: $(basename "$latest")"
    else
        echo "FAIL: no $kind snapshot"
        FAIL=1
    fi
done

if [ "$FAIL" -ne 0 ]; then
    echo "RESULT: CHECK FAILED"
    exit 1
fi
echo "RESULT: ALL ARTIFACTS VALID"

# Full destructive apply only with explicit flags
if [ "$MODE" != "apply" ]; then
    exit 0
fi
if [ "$ASSUME_YES" != "yes" ]; then
    echo "Refusing destructive restore without --yes"
    exit 2
fi
read -p "OVERWRITE prod data from [$PG_DUMP]? [y/N] " -n 1 -r
echo ""
[[ $REPLY =~ ^[Yy]$ ]] || { echo "Cancelled."; exit 0; }

echo "Stopping stack..."
cd /opt/ai-consultant && docker compose stop postgres chromadb
echo "Restoring postgres..."
gunzip -c "$PG_DUMP" | docker exec -i ai-consultant-postgres \
    psql -U consultant -d consultant -q -f -
echo "Restoring chromadb snapshot..."
docker cp "$CHROMA_DB" ai-consultant-chromadb:/chroma/chroma/chroma.sqlite3
echo "Restoring VRM + config..."
docker cp "$BACKUP_BASE/vrm/vrm/." ai-consultant-avatar:/app/assets/vrm/
cp "$BACKUP_BASE"/config/env_* /opt/ai-consultant/.env 2>/dev/null || true
echo "Restarting stack..."
cd /opt/ai-consultant && docker compose up -d postgres chromadb
echo "APPLY DONE — verify with health checks + WS E2E."
