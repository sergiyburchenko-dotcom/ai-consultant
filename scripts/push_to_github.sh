#!/usr/bin/env bash
# Helper script to push project to GitHub using Personal Access Token
# Usage: ./scripts/push_to_github.sh <username> <repo-name> <pat-token>

set -e

USERNAME="$1"
REPO_NAME="$2"
TOKEN="$3"

if [ -z "$USERNAME" ] || [ -z "$REPO_NAME" ] || [ -z "$TOKEN" ]; then
  echo "Usage: $0 <github-username> <repo-name> <personal-access-token>"
  echo ""
  echo "Steps to create PAT:"
  echo "  1. Go to https://github.com/settings/tokens/new"
  echo "  2. Name: 'AI Consultant Push'"
  echo "  3. Expiration: 30 days (or your preference)"
  echo "  4. Scopes: select 'repo' (full control of private repositories)"
  echo "  5. Click 'Generate token' and copy it"
  echo ""
  echo "Steps to create repo:"
  echo "  1. Go to https://github.com/new"
  echo "  2. Repository name: $REPO_NAME (or your choice)"
  echo "  3. Visibility: Public or Private"
  echo "  4. Do NOT initialize with README, .gitignore, or license (we have them)"
  echo "  5. Click 'Create repository'"
  exit 1
fi

cd "$(dirname "$0")/.."

# Set remote
REMOTE_URL="https://${TOKEN}@github.com/${USERNAME}/${REPO_NAME}.git"
echo "[1/3] Setting remote to $REMOTE_URL (token hidden)"
git remote remove origin 2>/dev/null || true
git remote add origin "$REMOTE_URL"

# Verify config
echo ""
echo "[2/3] Current commit:"
git log --oneline -1

# Push
echo ""
echo "[3/3] Pushing to GitHub..."
git push -u origin main

# Cleanup: remove token from remote URL for security
git remote set-url origin "https://github.com/${USERNAME}/${REPO_NAME}.git"
echo ""
echo "✓ Done! Token removed from git config."
echo "View your repo: https://github.com/${USERNAME}/${REPO_NAME}"
