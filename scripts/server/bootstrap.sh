#!/usr/bin/env bash
# Bootstrap: install git if missing, then run provision.sh with curl|bash pattern.
# Usage: curl -sSL https://raw.githubusercontent.com/sergiyburchenko-dotcom/ai-consultant/main/scripts/server/bootstrap.sh | sudo DOMAIN=example.com ADMIN_EMAIL=admin@example.com bash
set -euo pipefail

if [ "$(id -u)" -ne 0 ]; then
  echo "ERROR: must run as root. Use: curl ... | sudo -E bash"
  exit 1
fi

# Install minimal prerequisites
export DEBIAN_FRONTEND=noninteractive
if ! command -v git &>/dev/null; then
  apt-get update
  apt-get install -y --no-install-recommends git ca-certificates curl
fi

# Clone or update repo
INSTALL_DIR="/opt/ai-consultant"
if [ ! -d "$INSTALL_DIR/.git" ]; then
  echo "[bootstrap] Cloning repo to $INSTALL_DIR..."
  git clone https://github.com/sergiyburchenko-dotcom/ai-consultant.git "$INSTALL_DIR"
else
  echo "[bootstrap] Repo exists, pulling latest..."
  (cd "$INSTALL_DIR" && git pull --rebase --autostash)
fi

# Run provision
cd "$INSTALL_DIR"
bash scripts/server/provision.sh "$@"
