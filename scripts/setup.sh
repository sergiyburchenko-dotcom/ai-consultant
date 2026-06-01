#!/bin/bash
# scripts/setup.sh
# Початкове налаштування проекту

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

cd "$PROJECT_DIR"

# Кольори
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

echo "======================================"
echo "  AI Avatar Consultant - Setup"
echo "======================================"
echo ""

# ============================================
# 1. Перевірка Docker
# ============================================
echo "→ Перевірка Docker..."
if ! command -v docker &> /dev/null; then
    echo -e "${RED}✗ Docker не знайдено${NC}"
    echo "Встановіть Docker: https://docs.docker.com/engine/install/ubuntu/"
    exit 1
fi
echo -e "${GREEN}✓ Docker $(docker --version | awk '{print $3}' | tr -d ',')${NC}"

# ============================================
# 2. Перевірка Docker Compose
# ============================================
echo "→ Перевірка Docker Compose..."
if ! command -v docker compose &> /dev/null; then
    echo -e "${RED}✗ Docker Compose не знайдено${NC}"
    exit 1
fi
echo -e "${GREEN}✓ Docker Compose $(docker compose version --short)${NC}"

# ============================================
# 3. Перевірка NVIDIA Docker
# ============================================
echo "→ Перевірка NVIDIA Docker..."
if docker run --rm --gpus all nvidia/cuda:12.1.1-base-ubuntu22.04 nvidia-smi &> /dev/null; then
    echo -e "${GREEN}✓ NVIDIA Docker OK${NC}"
    GPU_AVAILABLE=true
else
    echo -e "${YELLOW}⚠ NVIDIA Docker не налаштовано (сервіси працюватимуть без GPU)${NC}"
    GPU_AVAILABLE=false
fi

# ============================================
# 4. Створення .env файлу
# ============================================
echo ""
echo "→ Налаштування .env файлу..."
if [ ! -f .env ]; then
    cp .env.example .env
    echo -e "${GREEN}✓ Створено .env файл${NC}"

    # Генеруємо випадкові паролі та секрети
    echo ""
    echo "→ Генерація паролів..."

    POSTGRES_PASS=$(openssl rand -base64 24 | tr -d '/+=' | head -c 32)
    JWT_SECRET=$(openssl rand -hex 32)
    GRAFANA_PASS=$(openssl rand -base64 16 | tr -d '/+=' | head -c 16)

    sed -i "s/^POSTGRES_PASSWORD=.*/POSTGRES_PASSWORD=$POSTGRES_PASS/" .env
    sed -i "s/^JWT_SECRET=.*/JWT_SECRET=$JWT_SECRET/" .env
    sed -i "s/^GRAFANA_PASSWORD=.*/GRAFANA_PASSWORD=$GRAFANA_PASS/" .env

    echo -e "${GREEN}✓ Паролі згенеровані автоматично${NC}"
    echo -e "${YELLOW}  PostgreSQL: $POSTGRES_PASS${NC}"
    echo -e "${YELLOW}  Grafana:    $GRAFANA_PASS${NC}"
    echo -e "${YELLOW}  JWT Secret: ${JWT_SECRET:0:16}...${NC}"
    echo ""
    echo -e "${YELLOW}⚠ Збережіть ці паролі в безпечному місці!${NC}"
else
    echo -e "${YELLOW}⚠ .env вже існує, пропускаємо${NC}"
fi

# ============================================
# 5. Створення директорій
# ============================================
echo ""
echo "→ Створення директорій..."
mkdir -p \
    logs \
    data \
    backups \
    knowledge/data \
    avatar-service/assets \
    avatar-service/models \
    monitoring/grafana/dashboards \
    monitoring/grafana/provisioning/datasources \
    monitoring/grafana/provisioning/dashboards \
    nginx/ssl

echo -e "${GREEN}✓ Директорії створено${NC}"

# ============================================
# 6. SSL сертифікат
# ============================================
echo ""
echo "→ Генерація SSL сертифікату..."
if [ ! -f nginx/ssl/cert.pem ] || [ ! -f nginx/ssl/key.pem ]; then
    bash scripts/generate_ssl.sh
    echo -e "${GREEN}✓ SSL сертифікат створено${NC}"
else
    echo -e "${YELLOW}⚠ SSL сертифікат вже існує${NC}"
fi

# ============================================
# 7. Збірка Docker images
# ============================================
echo ""
echo "→ Збірка Docker images (це може зайняти 10-20 хвилин)..."
echo "  Press Ctrl+C to skip build, run 'make build' later"
echo ""
sleep 3

docker compose build --parallel
echo -e "${GREEN}✓ Збірка завершена${NC}"

# ============================================
# 8. Запуск сервісів
# ============================================
echo ""
echo "→ Запуск сервісів..."
docker compose up -d

# ============================================
# 9. Очікування готовності
# ============================================
echo ""
echo "→ Очікування готовності сервісів..."
sleep 15

# Перевірка статусу
HEALTHY=true
for service in postgres redis chromadb; do
    if ! docker compose ps $service | grep -q "Up"; then
        echo -e "${RED}✗ $service не запустився${NC}"
        HEALTHY=false
    fi
done

if [ "$HEALTHY" = true ]; then
    echo -e "${GREEN}✓ Базові сервіси запущені${NC}"
else
    echo -e "${YELLOW}⚠ Деякі сервіси не запустились, перевірте 'docker compose logs'${NC}"
fi

# ============================================
# 10. Завантаження LLM моделі
# ============================================
echo ""
echo "→ Завантаження LLM моделі (~5GB, потребує часу)..."
echo "  Press Ctrl+C to skip, run 'make pull-models' later"
echo ""
sleep 3

docker compose exec -T llm-service ollama pull llama3.1:8b-instruct-q5_K_M 2>/dev/null || \
    echo -e "${YELLOW}⚠ Модель не завантажилась. Запустіть 'make pull-models' пізніше${NC}"

# ============================================
# 11. Підсумок
# ============================================
echo ""
echo "======================================"
echo "  ✓ Setup Complete!"
echo "======================================"
echo ""
echo "Наступні кроки:"
echo ""
echo "  1. Перевірте статус:    make status"
echo "  2. Ініціалізуйте БД:    make init-db"
echo "  3. Завантажте KB:       make init-kb"
echo "  4. Перегляньте логи:    make logs"
echo ""
echo "Доступні сервіси:"
echo "  Frontend:    https://localhost (або http://localhost)"
echo "  API:         http://localhost/api"
echo "  Grafana:     http://localhost:3001"
echo "  Prometheus:  http://localhost:9090"
echo ""
echo "Корисні команди:"
echo "  make help       - показати всі команди"
echo "  make logs       - логи всіх сервісів"
echo "  make status     - статус сервісів"
echo "  make shell-backend  - shell в backend"
echo ""
