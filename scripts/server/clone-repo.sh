#!/usr/bin/env bash
# Clone or update the AI Consultant repository.
# Args: <repo-url>  (default: github.com/sergiyburchenko-dotcom/ai-consultant)
# Idempotent: pulls if already cloned.
set -euo pipefail

if [ "$(id -u)" -ne 0 ]; then
  echo "Please run as root: sudo $0"
  exit 1
fi

REPO_URL="${1:-https://github.com/sergiyburchenko-dotcom/ai-consultant.git}"
TARGET_USER="${SUDO_USER:-ubuntu}"
INSTALL_DIR="/opt/ai-consultant"

echo "[repo] Using URL: $REPO_URL"
echo "[repo] Target: $INSTALL_DIR (user: $TARGET_USER)"

if [ -d "$INSTALL_DIR/.git" ]; then
  echo "[repo] Already cloned, pulling latest..."
  cd "$INSTALL_DIR"
  sudo -u "$TARGET_USER" git pull --rebase --autostash || {
    echo "[repo] Pull failed, attempting reset..."
    sudo -u "$TARGET_USER" git fetch origin
    sudo -u "$TARGET_USER" git reset --hard origin/main
  }
else
  echo "[repo] Cloning..."
  mkdir -p /opt
  chown "$TARGET_USER:$TARGET_USER" /opt
  sudo -u "$TARGET_USER" git clone "$REPO_URL" "$INSTALL_DIR"
  cd "$INSTALL_DIR"
fi

# Set safe directory for git
git config --global --add safe.directory "$INSTALL_DIR"

# Ensure all submodules
if [ -f .gitmodules ]; then
  sudo -u "$TARGET_USER" git submodule update --init --recursive
fi

echo "[repo] ✓ Repository at $INSTALL_DIR"
cd "$INSTALL_DIR"
sudo -u "$TARGET_USER" git log --oneline -1
