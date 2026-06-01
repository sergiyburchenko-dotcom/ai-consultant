#!/bin/bash
# scripts/generate_ssl.sh
# Генерує самопідписаний SSL сертифікат для розробки

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SSL_DIR="$SCRIPT_DIR/../nginx/ssl"

mkdir -p "$SSL_DIR"

echo "======================================"
echo "  SSL Certificate Generator"
echo "======================================"
echo ""

# Перевірити чи сертифікат вже існує
if [ -f "$SSL_DIR/cert.pem" ] && [ -f "$SSL_DIR/key.pem" ]; then
    echo "SSL certificates already exist in $SSL_DIR"
    read -p "Regenerate? [y/N] " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        echo "Skipped."
        exit 0
    fi
fi

# Запитати параметри
read -p "Country (C) [UA]: " COUNTRY
COUNTRY=${COUNTRY:-UA}

read -p "State (ST) [Kyiv]: " STATE
STATE=${STATE:-Kyiv}

read -p "Locality (L) [Kyiv]: " LOCALITY
LOCALITY=${LOCALITY:-Kyiv}

read -p "Organization (O) [University]: " ORG
ORG=${ORG:-University}

read -p "Organizational Unit (OU) [IT]: " OU
OU=${OU:-IT}

read -p "Common Name (CN) [localhost]: " CN
CN=${CN:-localhost}

# Згенерувати
echo ""
echo "Generating self-signed SSL certificate..."
echo "  Country: $COUNTRY"
echo "  State: $STATE"
echo "  Locality: $LOCALITY"
echo "  Organization: $ORG"
echo "  OU: $OU"
echo "  CN: $CN"
echo ""

openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
    -keyout "$SSL_DIR/key.pem" \
    -out "$SSL_DIR/cert.pem" \
    -subj "/C=$COUNTRY/ST=$STATE/L=$LOCALITY/O=$ORG/OU=$OU/CN=$CN"

# Встановити правильні дозволи
chmod 600 "$SSL_DIR/key.pem"
chmod 644 "$SSL_DIR/cert.pem"

echo ""
echo "======================================"
echo "  SSL Certificate Generated!"
echo "======================================"
echo ""
echo "  Certificate: $SSL_DIR/cert.pem"
echo "  Private Key: $SSL_DIR/key.pem"
echo "  Valid for:   365 days"
echo ""
echo "NOTE: This is a SELF-SIGNED certificate."
echo "      Your browser will show a security warning."
echo "      For production, use Let's Encrypt or commercial CA."
echo ""
