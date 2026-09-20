#!/bin/sh
DB="/var/lib/grafana/grafana.db"

echo "=== Before: dashboard resources ==="
sqlite3 "$DB" "SELECT guid, name FROM resource WHERE resource LIKE '%ashboard%';"

echo "=== Delete ai-consultant-prometheus ==="
sqlite3 "$DB" "DELETE FROM resource WHERE name = 'ai-consultant-prometheus';"

echo "=== Cleanup resource_blob ==="
sqlite3 "$DB" ".schema resource_blob" 2>/dev/null
sqlite3 "$DB" "DELETE FROM resource_blob WHERE guid NOT IN (SELECT guid FROM resource);" 2>/dev/null || true

echo "=== After: dashboard resources ==="
sqlite3 "$DB" "SELECT guid, name FROM resource WHERE resource LIKE '%ashboard%';"

echo "=== All remaining ==="
sqlite3 "$DB" "SELECT COUNT(*) as total FROM resource;"
