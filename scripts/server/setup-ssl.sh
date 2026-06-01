#!/usr/bin/env bash
# Set up Let's Encrypt SSL for a domain.
# Args: <domain> <email>  (both required)
# Idempotent: skips if certificate already exists.
set -euo pipefail

if [ "$(id -u)" -ne 0 ]; then
  echo "Please run as root: sudo $0"
  exit 1
fi

DOMAIN="${1:-}"
EMAIL="${2:-}"

if [ -z "$DOMAIN" ] || [ -z "$EMAIL" ]; then
  echo "Usage: $0 <domain> <email>"
  echo "Example: $0 consultant.example.com admin@example.com"
  exit 1
fi

echo "[ssl] Setting up Let's Encrypt for $DOMAIN..."

# Check if cert already exists
if [ -d "/etc/letsencrypt/live/$DOMAIN" ]; then
  echo "[ssl] ✓ Certificate already exists for $DOMAIN"
  certbot certificates
  exit 0
fi

# Pre-flight: ensure domain resolves to this server
SERVER_IP=$(curl -s ifconfig.me 2>/dev/null || hostname -I | awk '{print $1}')
DOMAIN_IP=$(dig +short "$DOMAIN" 2>/dev/null | head -1)
if [ -n "$DOMAIN_IP" ] && [ "$SERVER_IP" != "$DOMAIN_IP" ]; then
  echo "[ssl] ⚠️  $DOMAIN resolves to $DOMAIN_IP, but this server is $SERVER_IP"
  echo "[ssl] Continuing anyway (you may need to update DNS)"
fi

# Get certificate (nginx plugin)
echo "[ssl] Requesting certificate..."
certbot --nginx \
  --non-interactive \
  --agree-tos \
  --email "$EMAIL" \
  --domains "$DOMAIN" \
  --redirect

# Test auto-renewal
certbot renew --dry-run

echo "[ssl] ✓ SSL configured for https://$DOMAIN"
echo "[ssl] Certificates at: /etc/letsencrypt/live/$DOMAIN/"
echo "[ssl] Auto-renewal: certbot.timer (systemd)"
