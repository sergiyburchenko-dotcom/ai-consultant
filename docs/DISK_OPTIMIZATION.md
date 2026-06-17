# AI Consultant — Disk Optimization Strategy

## Problem

Server `csai02.srv.karazin.ua` has **581 GB / 915 GB used (63%)**, with only 289 GB free. Docker Build Cache alone consumes **462 GB** — half of the entire disk.

---

## Disk Usage Breakdown

### Current State (2026-06-12)

| Category | Size | Details |
|----------|------|---------|
| Docker Build Cache | **462 GB** | 424 GB reclaimable |
| Docker Images | **394 GB** | 16.4 GB reclaimable (unused/dangling) |
| Backups | **51 GB** | 8 daily backups × ~12 GB each |
| Snap Packages | **9.4 GB** | firefox, thunderbird, gnome on a server |
| Docker Containers | **3.3 GB** | Active — not reclaimable |
| Docker Volumes | **13.6 GB** | ollama 10.2 GB, avatar 2.1 GB, etc. |
| System (/usr, /var) | **~15 GB** | OS + packages |
| Other (/boot, /home) | **~1 GB** | Minimal |

### Where the 462 GB Build Cache Comes From

Every `docker build` creates cache layers. Over time (especially during development with frequent rebuilds), this accumulates. Each full rebuild of the avatar-service (~21 GB image) leaves behind old layer cache.

---

## Optimization Strategy

### Phase 1: Safe Cleanup (Immediate)

These commands are **safe to run** — they remove only unused data.

| Action | Space Freed | Risk |
|--------|-------------|------|
| `docker builder prune -a -f` | ~424 GB | None — only unused build cache |
| `docker image prune -a -f` | ~16 GB | None — only images not used by any container |
| Delete old backups (keep 3) | ~30 GB | Low — keep latest 3 for rollback |

**Total Phase 1: ~470 GB freed**

### Phase 2: Optional Cleanup

| Action | Space Freed | Risk |
|--------|-------------|------|
| Remove snap packages | ~8 GB | Medium — need to verify nothing depends on them |
| Remove `nvidia/cuda:12.2.0-base` | 341 MB | Low — check if any container uses it |
| Remove `hello-world` image | 26 KB | None |

**Total Phase 2: ~8 GB freed**

### Phase 3: Backup to sda (When Ready)

If sda disk is mounted:

| Action | Space Freed | Notes |
|--------|-------------|-------|
| Move backups to /mnt/hdd1 | ~51 GB | Cron job writes directly to sda |
| Configure rotation on sda | — | Keep 7-14 days on HDD |

---

## Script: `scripts/disk_optimization.sh`

### Purpose

Interactive diagnostic script that:
1. Reports current disk usage (Docker, backups, snap)
2. Lists all Docker images, volumes, and their sizes
3. Prints ready-to-copy optimization commands
4. Shows expected results

### Usage

```bash
# On the server:
cd /opt/ai-consultant
bash scripts/disk_optimization.sh
```

### What It Does

```
Phase 1: Reports current disk state
  ├── df -h (disk free)
  ├── docker system df (Docker summary)
  ├── Top disk consumers (build cache, images, volumes, backups, snap)
  ├── Docker images (non-project)
  ├── Docker volumes with sizes
  └── Backup details

Phase 2: Prints optimization commands
  ├── docker builder prune -a -f     → ~424 GB
  ├── docker image prune -a -f       → ~16 GB
  ├── rm -rf old backups             → ~30 GB
  ├── snap remove (optional)         → ~8 GB
  └── cron job (weekly cleanup)

Phase 3: Shows expected results
  ├── Before: 581 GB / 915 GB (63%)
  └── After:  ~105 GB / 915 GB (11%)
```

### Output Example

```
============================================
  AI Consultant — Disk Optimization Report
============================================

=== CURRENT DISK STATE ===
/dev/nvme0n1p2  915G  581G  289G  67% /

=== DOCKER DISK USAGE ===
TYPE            TOTAL     ACTIVE    SIZE      RECLAIMABLE
Images          31        25        394.3GB   16.4GB (4%)
Containers      26        26        3.288GB   0B (0%)
Local Volumes   11        11        13.58GB   0B (0%)
Build Cache     735       0         462.3GB   423.9GB

============================================
  OPTIMIZATION COMMANDS
============================================

# 1. FREE ~424 GB: Clear Docker build cache (SAFE)
docker builder prune -a -f

# 2. FREE ~16 GB: Remove unused/dangling images
docker image prune -a -f

...

============================================
  EXPECTED RESULTS
============================================

Before: 581 GB / 915 GB used (63%)
After:  ~105 GB / 915 GB used (11%)
Freed:  ~476 GB
```

---

## Execution Plan

### Step 1: Run Diagnostic

```bash
cd /opt/ai-consultant
bash scripts/disk_optimization.sh
```

Review the output. Verify the numbers match expectations.

### Step 2: Execute Cleanup

```bash
# 1. Build cache (biggest win)
docker builder prune -a -f

# 2. Unused images
docker image prune -a -f

# 3. Old backups (keep last 3)
rm -rf /backups/ai-consultant/20260606_170306
rm -rf /backups/ai-consultant/20260607_030001
rm -rf /backups/ai-consultant/20260607_040001
rm -rf /backups/ai-consultant/20260608_030001
rm -rf /backups/ai-consultant/20260609_030001

# 4. Verify
df -h /
docker system df
```

### Step 3: Prevent Future Waste

Add weekly cleanup to cron:

```bash
# Open crontab
crontab -e

# Add this line (every Sunday at 3 AM):
0 3 * * 0 docker builder prune -a -f && docker image prune -f && docker volume prune -f
```

### Step 4: Move Backups to sda (Optional)

After sda is mounted at `/mnt/hdd1`:

```bash
# Update backup script to use sda
# In /opt/ai-consultant/scripts/backup.sh, change:
BACKUP_DIR="/backups/ai-consultant"
# To:
BACKUP_DIR="/mnt/hdd1/ai-consultant"

# Move existing backups (if sda is the target)
mv /backups/ai-consultant/* /mnt/hdd1/ai-consultant/

# Update cron to use new path
```

---

## Risk Assessment

| Action | Risk Level | Reversible | Notes |
|--------|------------|------------|-------|
| `docker builder prune -a` | **None** | No (cache only) | Containers unaffected |
| `docker image prune -a` | **None** | Yes (re-pull) | Only unused images |
| Delete old backups | **Low** | No | Keep 3 latest for safety |
| Remove snap packages | **Medium** | Yes (reinstall) | Check dependencies first |
| Move backups to sda | **Low** | Yes | Verify sda is healthy |

---

## Monitoring

After cleanup, monitor disk usage:

```bash
# Quick check
df -h /

# Docker-specific
docker system df

# Full report (re-run the script)
bash scripts/disk_optimization.sh
```

Set up a cron alert for disk >80%:

```bash
# In crontab:
0 */6 * * * USAGE=$(df / | tail -1 | awk '{print $5}' | tr -d '%'); [ "$USAGE" -gt 80 ] && echo "Disk usage: ${USAGE}%" | mail -s "ALERT: Disk space" admin2@karazin.ua
```

---

## Disk Layout

| Device | Size | Filesystem | Mount | Purpose |
|--------|------|------------|-------|---------|
| /dev/nvme0n1p2 | 931 GB | ext4 | / | OS + Docker |
| /dev/nvme0n1p1 | 1 GB | vfat | /boot/efi | EFI boot |
| /dev/sda1 | **3.6 TB** | ext4 | /mnt/backup | Backups (configured 2026-06-12) |
| **Total** | **4.5 TB** | | | |

After optimization: **~105 GB** on nvme + **3.6 TB** on sda for backups.
