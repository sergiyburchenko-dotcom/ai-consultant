#!/bin/bash
# AI Consultant — Disk Optimization Script
# Server: csai02.srv.karazin.ua
# Date: 2026-06-12
#
# SAFETY: All commands are dry-run first. Review before executing.

set -euo pipefail

echo "============================================"
echo "  AI Consultant — Disk Optimization Report"
echo "============================================"
echo ""

# ---- CURRENT STATE ----
echo "=== CURRENT DISK STATE ==="
df -h / | tail -1
echo ""

echo "=== DOCKER DISK USAGE ==="
docker system df
echo ""

echo "=== TOP DISK CONSUMERS ==="
echo "1. Docker Build Cache:  $(docker system df | grep 'Build Cache' | awk '{print $4}')"
echo "2. Docker Images:       $(docker system df | grep 'Images' | awk '{print $4}')"
echo "3. Docker Volumes:      $(docker system df | grep 'Local Volumes' | awk '{print $4}')"
echo "4. Backups:             $(du -sh /backups 2>/dev/null | awk '{print $1}')"
echo "5. Snap Packages:       $(du -sh /snap 2>/dev/null | awk '{print $1}')"
echo ""

echo "=== DOCKER IMAGES (non-project, potentially unused) ==="
docker images --format '{{.Repository}}:{{.Tag}}\t{{.Size}}' | grep -v ai-consultant | sort -t$'\t' -k2 -rh
echo ""

echo "=== DOCKER VOLUMES ==="
for v in $(docker volume ls --format '{{.Name}}'); do
    size=$(docker run --rm -v "$v":/data alpine sh -c 'du -sh /data' 2>/dev/null | awk '{print $1}')
    echo "  $v: $size"
done
echo ""

echo "=== BACKUP DETAILS ==="
du -sh /backups/ai-consultant/* 2>/dev/null | sort -rh
echo ""

echo "============================================"
echo "  OPTIMIZATION COMMANDS"
echo "============================================"
echo ""
echo "# 1. FREE ~424 GB: Clear Docker build cache (SAFE)"
echo "docker builder prune -a -f"
echo ""
echo "# 2. FREE ~16 GB: Remove unused/dangling images"
echo "docker image prune -a -f"
echo ""
echo "# 3. FREE ~30 GB: Keep only last 3 backups (SAFE)"
echo "# Current: 8 backups × ~6.5 GB avg = 51 GB"
echo "# Keep: 3 backups × ~12 GB = 36 GB"
echo "# Delete 5 oldest: 20260606, 20260607 (x2), 20260608, 20260609"
echo "rm -rf /backups/ai-consultant/20260606_170306"
echo "rm -rf /backups/ai-consultant/20260607_030001"
echo "rm -rf /backups/ai-consultant/20260607_040001"
echo "rm -rf /backups/ai-consultant/20260608_030001"
echo "rm -rf /backups/ai-consultant/20260609_030001"
echo ""
echo "# 4. FREE ~8 GB: Remove unused snap packages (OPTIONAL)"
echo "sudo snap remove firefox"
echo "sudo snap remove thunderbird"
echo "sudo snap remove gnome-42-2204"
echo ""
echo "# 5. FREE ~1 GB: Remove duplicate/old images"
echo "# chromadb/chroma:latest and chromadb/chroma:0.4.24 are both used"
echo "# nvidia/cuda:12.2.0-base-ubuntu22.04 (341MB) - check if needed"
echo ""
echo "# 6. PREVENT FUTURE WASTE: Add to cron (weekly cleanup)"
echo "# 0 3 * * 0 docker builder prune -a -f && docker image prune -f && docker volume prune -f"
echo ""
echo "============================================"
echo "  EXPECTED RESULTS"
echo "============================================"
echo ""
echo "Before: 581 GB / 915 GB used (63%)"
echo "After:  ~105 GB / 915 GB used (11%)"
echo "Freed:  ~476 GB"
