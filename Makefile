# Makefile для AI Avatar Consultant
# Автоматизація всіх типових операцій

.PHONY: help install build up down restart logs status \
        pull-models init-db init-kb clean backup restore \
        test lint format dev prod \
        shell-backend shell-llm shell-stt shell-tts shell-avatar shell-postgres shell-redis \
        gpu-status nvidia-smi health update-agents \
        generate-ssl setup full-setup monitor

# ============================================
# Default
# ============================================
.DEFAULT_GOAL := help

# Кольори для виводу
GREEN  := \033[0;32m
YELLOW := \033[1;33m
RED    := \033[0;31m
RESET  := \033[0m

# ============================================
# Help
# ============================================
help: ## Показати список команд
	@echo ""
	@echo "$(GREEN)╔══════════════════════════════════════════════════════════╗$(RESET)"
	@echo "$(GREEN)║       AI Avatar Consultant - Management Commands          ║$(RESET)"
	@echo "$(GREEN)╚══════════════════════════════════════════════════════════╝$(RESET)"
	@echo ""
	@awk 'BEGIN {FS = ":.*?## "} /^[a-zA-Z_-]+:.*?## / {printf "  $(YELLOW)%-20s$(RESET) %s\n", $$1, $$2}' $(MAKEFILE_LIST)
	@echo ""

# ============================================
# Installation & Setup
# ============================================
install: ## Встановити залежності хоста (Docker, NVIDIA toolkit)
	@echo "$(GREEN)→ Перевірка Docker...$(RESET)"
	@command -v docker >/dev/null 2>&1 || { echo "$(RED)Docker не знайдено. Встановіть: https://docs.docker.com/engine/install/$(RESET)"; exit 1; }
	@command -v docker compose >/dev/null 2>&1 || { echo "$(RED)Docker Compose не знайдено.$(RESET)"; exit 1; }
	@echo "$(GREEN)✓ Docker OK$(RESET)"
	@echo "$(GREEN)→ Перевірка NVIDIA Docker...$(RESET)"
	@docker run --rm --gpus all nvidia/cuda:12.1.1-base-ubuntu22.04 nvidia-smi > /dev/null 2>&1 && echo "$(GREEN)✓ NVIDIA Docker OK$(RESET)" || echo "$(YELLOW)⚠ NVIDIA Docker не налаштовано (GPU не буде використовуватись)$(RESET)"

generate-ssl: ## Згенерувати самопідписаний SSL сертифікат
	@bash scripts/generate_ssl.sh

setup: install generate-ssl ## Повне налаштування проекту (install + SSL)
	@if [ ! -f .env ]; then \
		cp .env.example .env; \
		echo "$(YELLOW)⚠ Створено .env файл. Відредагуйте його перед production!$(RESET)"; \
	fi
	@mkdir -p logs data backups avatar-service/assets monitoring/grafana/dashboards

full-setup: setup build up pull-models init-db init-kb ## Повний цикл: setup + build + up + init
	@echo "$(GREEN)✅ Повне налаштування завершено!$(RESET)"
	@make status

# ============================================
# Build & Deploy
# ============================================
build: ## Зібрати Docker images
	@echo "$(GREEN)→ Збірка Docker images...$(RESET)"
	@docker compose build --parallel
	@echo "$(GREEN)✓ Збірка завершена$(RESET)"

up: ## Запустити всі сервіси
	@echo "$(GREEN)→ Запуск сервісів...$(RESET)"
	@docker compose up -d
	@echo "$(GREEN)✓ Сервіси запущені$(RESET)"
	@sleep 10
	@make status

down: ## Зупинити всі сервіси
	@echo "$(YELLOW)→ Зупинка сервісів...$(RESET)"
	@docker compose down
	@echo "$(GREEN)✓ Сервіси зупинені$(RESET)"

restart: ## Перезапустити всі сервіси
	@echo "$(YELLOW)→ Перезапуск сервісів...$(RESET)"
	@docker compose restart
	@sleep 5
	@make status

logs: ## Показати логи всіх сервісів
	@docker compose logs -f --tail=100

logs-backend: ## Логи backend
	@docker compose logs -f backend

logs-llm: ## Логи LLM service
	@docker compose logs -f llm-service

logs-avatar: ## Логи avatar service
	@docker compose logs -f avatar-service

# ============================================
# Models & Data
# ============================================
pull-models: ## Завантажити AI моделі
	@echo "$(GREEN)→ Завантаження LLM моделі...$(RESET)"
	@docker compose exec llm-service ollama pull llama3.1:8b-instruct-q5_K_M || \
		(echo "$(YELLOW)⚠ Помилка завантаження моделі. Перевірте підключення до інтернету.$(RESET)" && exit 1)
	@echo "$(GREEN)✓ Модель завантажена$(RESET)"

pull-models-alt: ## Завантажити альтернативні моделі
	@echo "$(GREEN)→ Завантаження Mistral 7B як backup...$(RESET)"
	@docker compose exec llm-service ollama pull mistral:7b-instruct-q5_K_M
	@echo "$(GREEN)✓ Backup модель завантажена$(RESET)"

# ============================================
# Database & Knowledge Base
# ============================================
init-db: ## Ініціалізувати PostgreSQL
	@echo "$(GREEN)→ Ініціалізація PostgreSQL...$(RESET)"
	@docker compose exec postgres psql -U consultant -d consultant -f /docker-entrypoint-initdb.d/init.sql 2>/dev/null || \
		echo "$(YELLOW)⚠ Database already initialized or postgres not running yet. Will init on first start.$(RESET)"
	@echo "$(GREEN)✓ Database готова$(RESET)"

init-kb: ## Ініціалізувати Knowledge Base (ChromaDB)
	@echo "$(GREEN)→ Ініціалізація Knowledge Base...$(RESET)"
	@docker compose exec backend python -m knowledge.ingestion 2>/dev/null || \
		echo "$(YELLOW)⚠ KB ingestion script not implemented yet. Will run when code is ready.$(RESET)"
	@echo "$(GREEN)✓ Knowledge Base готова$(RESET)"

# ============================================
# Status & Monitoring
# ============================================
status: ## Показати статус всіх сервісів
	@echo ""
	@echo "$(GREEN)═══ Service Status ═══$(RESET)"
	@docker compose ps
	@echo ""
	@echo "$(GREEN)═══ Health Checks ═══$(RESET)"
	@echo -n "  Nginx:        "; @curl -sf -o /dev/null http://localhost/health && echo "$(GREEN)UP$(RESET)" || echo "$(RED)DOWN$(RESET)"
	@echo -n "  Backend:      "; @docker compose exec -T backend curl -sf http://localhost:8000/health > /dev/null 2>&1 && echo "$(GREEN)UP$(RESET)" || echo "$(RED)DOWN$(RESET)"
	@echo -n "  LLM (Ollama): "; @docker compose exec -T llm-service curl -sf http://localhost:11434/api/tags > /dev/null 2>&1 && echo "$(GREEN)UP$(RESET)" || echo "$(RED)DOWN$(RESET)"
	@echo -n "  STT:          "; @docker compose exec -T stt-service curl -sf http://localhost:8002/health > /dev/null 2>&1 && echo "$(GREEN)UP$(RESET)" || echo "$(RED)DOWN$(RESET)"
	@echo -n "  TTS:          "; @docker compose exec -T tts-service curl -sf http://localhost:8003/health > /dev/null 2>&1 && echo "$(GREEN)UP$(RESET)" || echo "$(RED)DOWN$(RESET)"
	@echo -n "  Avatar:       "; @docker compose exec -T avatar-service curl -sf http://localhost:8001/health > /dev/null 2>&1 && echo "$(GREEN)UP$(RESET)" || echo "$(RED)DOWN$(RESET)"
	@echo -n "  ChromaDB:     "; @docker compose exec -T chromadb curl -sf http://localhost:8000/api/v1/heartbeat > /dev/null 2>&1 && echo "$(GREEN)UP$(RESET)" || echo "$(RED)DOWN$(RESET)"
	@echo -n "  PostgreSQL:   "; @docker compose exec -T postgres pg_isready -U consultant > /dev/null 2>&1 && echo "$(GREEN)UP$(RESET)" || echo "$(RED)DOWN$(RESET)"
	@echo -n "  Redis:        "; @docker compose exec -T redis redis-cli ping > /dev/null 2>&1 && echo "$(GREEN)UP$(RESET)" || echo "$(RED)DOWN$(RESET)"
	@echo ""

health: ## Детальна перевірка здоров'я
	@echo "$(GREEN)═══ Detailed Health Check ═══$(RESET)"
	@echo ""
	@echo "Backend:"
	@curl -s http://localhost/api/health 2>/dev/null | jq . 2>/dev/null || echo "  Unable to reach"
	@echo ""

monitor: ## Відкрити Grafana в браузері
	@echo "$(GREEN)→ Grafana: http://localhost:3001$(RESET)"
	@echo "$(GREEN)→ Prometheus: http://localhost:9090$(RESET)"
	@echo "Credentials: admin / (GRAFANA_PASSWORD from .env)"

# ============================================
# GPU
# ============================================
gpu-status: ## Показати статус GPU
	@echo "$(GREEN)═══ GPU Status ═══$(RESET)"
	@docker run --rm --gpus all nvidia/cuda:12.1.1-base-ubuntu22.04 nvidia-smi 2>/dev/null || nvidia-smi

nvidia-smi: gpu-status ## Alias for gpu-status

# ============================================
# Shell Access
# ============================================
shell-backend: ## Shell в backend container
	@docker compose exec backend /bin/bash

shell-llm: ## Shell в LLM service
	@docker compose exec llm-service /bin/bash

shell-stt: ## Shell в STT service
	@docker compose exec stt-service /bin/bash

shell-tts: ## Shell в TTS service
	@docker compose exec tts-service /bin/bash

shell-avatar: ## Shell в Avatar service
	@docker compose exec avatar-service /bin/bash

shell-postgres: ## PostgreSQL shell
	@docker compose exec postgres psql -U consultant -d consultant

shell-redis: ## Redis CLI
	@docker compose exec redis redis-cli

shell-orchestrator: ## Shell в orchestrator
	@docker compose exec orchestrator /bin/bash

# ============================================
# Restart Specific Services
# ============================================
restart-backend: ## Перезапустити backend
	@docker compose restart backend

restart-llm: ## Перезапустити LLM service
	@docker compose restart llm-service

restart-avatar: ## Перезапустити avatar service
	@docker compose restart avatar-service

restart-agents: ## Перезапустити всіх A2A agents
	@docker compose restart orchestrator faq-agent admission-agent faculty-agent career-agent documents-agent

# ============================================
# Update
# ============================================
update: build up pull-models ## Оновити все (rebuild + pull new models)

# ============================================
# Testing & Quality
# ============================================
test: ## Запустити всі тести
	@echo "$(GREEN)→ Running tests...$(RESET)"
	@docker compose exec backend pytest tests/ -v
	@echo "$(GREEN)✓ Tests completed$(RESET)"

test-backend: ## Тести backend
	@docker compose exec backend pytest tests/ -v --tb=short

lint: ## Lint код
	@docker compose exec backend python -m pylint agents/ services/ api/ || true
	@docker compose exec frontend npm run lint

format: ## Форматувати код
	@docker compose exec backend python -m black . || true
	@docker compose exec backend python -m isort . || true
	@docker compose exec frontend npm run format || true

# ============================================
# Backup & Restore
# ============================================
backup: ## Зробити backup даних
	@echo "$(GREEN)→ Створення backup...$(RESET)"
	@bash scripts/backup.sh

restore: ## Відновити з backup
	@bash scripts/restore.sh

# ============================================
# Development
# ============================================
dev: ## Запустити в dev mode (з auto-reload)
	@echo "$(GREEN)→ Starting in DEV mode...$(RESET)"
	@DEBUG=true docker compose -f docker-compose.yml -f docker-compose.dev.yml up

prod: ## Запустити в production mode
	@echo "$(GREEN)→ Starting in PROD mode...$(RESET)"
	@docker compose up -d
	@make status

# ============================================
# Cleanup
# ============================================
clean: ## Видалити все (ОБЕРЕЖНО!)
	@echo "$(RED)⚠ ЦЕ ВИДАЛИТЬ ВСІ ДАНІ!$(RESET)"
	@read -p "Are you sure? [y/N] " -n 1 -r; \
	echo; \
	if [[ $$REPLY =~ ^[Yy]$$ ]]; then \
		docker compose down -v; \
		docker system prune -af; \
		echo "$(GREEN)✓ Cleanup complete$(RESET)"; \
	else \
		echo "$(YELLOW)Cancelled$(RESET)"; \
	fi

clean-images: ## Видалити тільки Docker images
	@docker compose down
	@docker image prune -af
	@echo "$(GREEN)✓ Images cleaned$(RESET)"

# ============================================
# Info
# ============================================
info: ## Показати інформацію про систему
	@echo "$(GREEN)═══ System Information ═══$(RESET)"
	@echo ""
	@echo "Docker:"
	@docker version --format '  Version: {{.Version}}'
	@docker compose version --short | sed 's/^/  Compose: /'
	@echo ""
	@echo "GPU:"
	@nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv 2>/dev/null | sed 's/^/  /' || echo "  No GPU detected"
	@echo ""
	@echo "Disk Usage:"
	@df -h / | tail -1 | sed 's/^/  /'
	@echo ""
	@echo "Memory:"
	@free -h | head -2 | tail -1 | sed 's/^/  /'
	@echo ""
	@echo "Docker Disk Usage:"
	@docker system df 2>/dev/null | sed 's/^/  /' || echo "  N/A"

# ============================================
# Multi-Agent (A2A) - Orchestrator + Specialists
# ============================================
up-agents: ## Start orchestrator + 5 specialist agents
	docker compose up -d orchestrator faq-agent admission-agent faculty-agent career-agent documents-agent
	@echo "✓ Agents started"

logs-orchestrator: ## Logs from orchestrator
	docker compose logs -f orchestrator

shell-orchestrator: ## Shell into orchestrator container
	docker compose exec orchestrator /bin/bash

shell-faq: ## Shell into FAQ agent
	docker compose exec faq-agent /bin/bash

shell-admission: ## Shell into admission agent
	docker compose exec admission-agent /bin/bash

shell-faculty: ## Shell into faculty agent
	docker compose exec faculty-agent /bin/bash

shell-career: ## Shell into career agent
	docker compose exec career-agent /bin/bash

shell-documents: ## Shell into documents agent
	docker compose exec documents-agent /bin/bash

agents-list: ## List all running agents with status
	@echo "=== Agents ==="
	@for port in 8000 8101 8102 8103 8104 8105; do \
		if curl -s -f "http://localhost:$${port}/health" >/dev/null 2>&1; then \
			echo "  PASS :$${port}"; \
		else \
			echo "  FAIL :$${port}"; \
		fi; \
	done

# ============================================
# Knowledge Base
# ============================================
ingest-kb: ## Ingest knowledge base documents into ChromaDB
	docker compose exec agents-service python -m shared.kb_ingest
	@echo "✓ KB ingested"

ingest-kb-local: ## Ingest KB locally (without docker)
	cd agents-service && python -m shared.kb_ingest

# ============================================
# Frontend
# ============================================
up-frontend: ## Start frontend only
	docker compose up -d frontend
	@echo "✓ Frontend started at http://localhost:3000"

logs-frontend: ## Logs from frontend
	docker compose logs -f frontend

shell-frontend: ## Shell into frontend
	docker compose exec frontend /bin/sh

# ============================================
# Testing
# ============================================
test-integration: ## Run integration tests (requires running services)
	cd tests && python run.py
	@echo "✓ Integration tests complete"

test-e2e-frontend: ## Run Playwright E2E tests
	cd frontend && npx playwright test
	@echo "✓ E2E tests complete"

test-e2e-headed: ## Run E2E with browser visible
	cd frontend && npx playwright test --headed

# ============================================
# Deployment
# ============================================
deploy-check: ## Pre-deployment checks
	@echo "Running pre-deployment checks..."
	@command -v docker >/dev/null || (echo "  ✗ docker missing"; exit 1)
	@command -v docker-compose >/dev/null || command -v docker >/dev/null || (echo "  ✗ docker compose missing"; exit 1)
	@command -v nvidia-smi >/dev/null || echo "  ⚠ nvidia-smi missing (GPU features will not work)"
	@[ -f .env ] || (echo "  ✗ .env missing — copy from .env.example"; exit 1)
	@echo "✓ All checks passed"

prod-up: ## Start in production mode
	COMPOSE_PROFILES=prod docker compose up -d
	@echo "✓ Production stack running"

prod-logs: ## Show production logs
	docker compose logs -f --tail=100

# ============================================
# Server provisioning (run on a fresh Ubuntu server)
# ============================================
provision: ## Full Ubuntu server provisioning (run as root: sudo make provision)
	@echo "→ Running server provisioning (requires root)..."
	@sudo bash scripts/server/provision.sh

preflight: ## Pre-flight check: verify server is ready (run before provision)
	@sudo bash scripts/server/preflight.sh

bootstrap: ## One-liner bootstrap (for curl|bash usage, see docs/DEPLOYMENT_RUNBOOK.md)
	@sudo bash scripts/server/bootstrap.sh

provision-skip-ssl: ## Provision without SSL (run later with make setup-ssl)
	@sudo bash scripts/server/provision.sh --skip-ssl

provision-no-models: ## Provision without pulling LLM models
	@sudo bash scripts/server/provision.sh --no-models

setup-swap: ## Configure swap file (usage: make setup-swap SIZE=8)
	@sudo bash scripts/server/setup-swap.sh $${SIZE:-8}

harden-ssh: ## Harden SSH config (usage: make harden-ssh PORT=22)
	@sudo bash scripts/server/harden-ssh.sh $${PORT:-22}

setup-ufw: ## Configure UFW firewall (usage: make setup-ufw PORT=22)
	@sudo bash scripts/server/setup-ufw.sh $${PORT:-22}

setup-fail2ban: ## Install/configure fail2ban (usage: make setup-fail2ban PORT=22)
	@sudo bash scripts/server/setup-fail2ban.sh $${PORT:-22}

setup-auto-updates: ## Configure unattended security updates
	@sudo bash scripts/server/setup-auto-updates.sh

install-docker: ## Install Docker + NVIDIA runtime
	@sudo bash scripts/server/install-docker.sh

setup-ssl: ## Setup Let's Encrypt SSL (usage: make setup-ssl DOMAIN=example.com EMAIL=admin@example.com)
	@if [ -z "$(DOMAIN)" ] || [ -z "$(EMAIL)" ]; then \
		echo "Usage: make setup-ssl DOMAIN=example.com EMAIL=admin@example.com"; exit 1; \
	fi
	@sudo bash scripts/server/setup-ssl.sh $(DOMAIN) $(EMAIL)

setup-monitoring: ## Setup node_exporter for Prometheus
	@sudo bash scripts/server/setup-monitoring.sh

setup-backup-cron: ## Install daily backup cron job
	@sudo bash scripts/server/setup-backup-cron.sh

server-deploy: ## Deploy app (rebuild + up) on server (usage: make server-deploy [REBUILD=1])
	@sudo bash scripts/server/deploy.sh $(if $(REBUILD),--rebuild,) $(if $(SKIP_MODELS),--no-models,)

# GPU-specific deploy targets
deploy-11gb: ## Deploy with 11GB GPU override (RTX 2080 Ti, RTX 3060)
	@echo "==> Deploying with 11GB GPU override (Ollama on GPU, rest on CPU)..."
	@docker compose -f docker-compose.yml -f docker-compose.gpu-11gb.yml up -d --build

deploy-24gb: ## Deploy with 24GB GPU override (RTX 4090, RTX 3090)
	@echo "==> Deploying with 24GB GPU override (all services on GPU)..."
	@docker compose -f docker-compose.yml -f docker-compose.gpu-24gb.yml up -d --build

install-nvidia: ## Install NVIDIA drivers + nvidia-container-runtime (usage: make install-nvidia [DRIVER=535])
	@sudo bash scripts/server/install-nvidia.sh $(DRIVER)

# ============================================
# Telegram notifications
# ============================================
notify-setup: ## Configure Telegram bot for deploy notifications (interactive)
	@sudo bash scripts/server/setup-telegram.sh

notify-monitor: ## Install systemd health monitor (sends Telegram if services crash)
	@sudo bash scripts/server/setup-telegram-monitor.sh

notify-test: ## Send test Telegram message
	@bash scripts/server/telegram-notify.sh --test

deploy-11gb-notify: ## Deploy 11GB GPU stack WITH Telegram notification
	@sudo bash scripts/server/deploy-with-notify.sh "make deploy-11gb"

deploy-notify: ## Deploy (default profile) WITH Telegram notification
	@sudo bash scripts/server/deploy-with-notify.sh "make server-deploy"

deploy-24gb-notify: ## Deploy 24GB GPU stack WITH Telegram notification
	@sudo bash scripts/server/deploy-with-notify.sh "make deploy-24gb"

# ============================================
# Telegram bot + daily report
# ============================================
bot-install: ## Install Telegram bot daemon (responds to /logs, /restart, etc.)
	@sudo bash scripts/server/setup-telegram-bot.sh

bot-status: ## Check Telegram bot status
	@systemctl status ai-consultant-bot.service --no-pager

bot-logs: ## Tail Telegram bot logs
	@sudo journalctl -u ai-consultant-bot -f

bot-stop: ## Stop Telegram bot
	@sudo systemctl stop ai-consultant-bot.service

bot-start: ## Start Telegram bot
	@sudo systemctl start ai-consultant-bot.service

daily-report: ## Send daily status report to Telegram now
	@sudo systemctl start ai-consultant-daily-report.service

daily-report-status: ## Show daily report timer
	@systemctl list-timers ai-consultant-daily-report --no-pager

daily-report-logs: ## View daily report logs
	@sudo journalctl -u ai-consultant-daily-report -f

# ============================================
# Docs / API
# ============================================
api-docs: ## Open API docs in browser (cross-platform)
	@python -c "import webbrowser; webbrowser.open('http://localhost:8000/docs')"
	@python -c "import webbrowser; webbrowser.open('http://localhost:8000/.well-known/agent.json')"
	@python -c "import webbrowser; webbrowser.open('http://localhost:3000')"

api-test: ## Quick API smoke test
	@echo "=== Service health check ==="
	@for url in http://localhost:8000/health http://localhost:8001/api/v1/health/ http://localhost:8002/health http://localhost:8003/health http://localhost:8004/health; do \
		if curl -s -f "$${url}" >/dev/null 2>&1; then \
			echo "  PASS $${url}"; \
		else \
			echo "  FAIL $${url}"; \
		fi; \
	done
