# AI University Consultant

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Docker](https://img.shields.io/badge/Docker-Ready-blue)](docker-compose.yml)
[![Python 3.11](https://img.shields.io/badge/Python-3.11-blue)](https://www.python.org)
[![Next.js 14](https://img.shields.io/badge/Next.js-14-black)](https://nextjs.org)
[![GitHub repo](https://img.shields.io/badge/GitHub-sergiyburchenko--dotcom%2Fai--consultant-blue)](https://github.com/sergiyburchenko-dotcom/ai-consultant)
[![GitHub stars](https://img.shields.io/github/stars/sergiyburchenko-dotcom/ai-consultant?style=social)](https://github.com/sergiyburchenko-dotcom/ai-consultant/stargazers)
[![GitHub forks](https://img.shields.io/github/forks/sergiyburchenko-dotcom/ai-consultant?style=social)](https://github.com/sergiyburchenko-dotcom/ai-consultant/network/members)
[![Last commit](https://img.shields.io/github/last-commit/sergiyburchenko-dotcom/ai-consultant)](https://github.com/sergiyburchenko-dotcom/ai-consultant/commits/main)

> Real-time, voice-enabled AI consultant for university applicants, powered by
> multi-agent A2A protocol, LivePortrait avatar, and Llama 3.1 with Ukrainian
> language support.

## ✨ Features

- 🎭 **Live avatar** — Lip-synced real-time avatar via LivePortrait + WebRTC
- 🗣️ **Voice in/out** — Faster-Whisper STT + Silero Ukrainian TTS
- 🤖 **Multi-agent** — 5 specialist agents (FAQ, Admission, Faculty, Career, Documents) + orchestrator
- 🔌 **A2A protocol** — Agent-to-Agent JSON-RPC 2.0 communication
- 🧠 **RAG** — BGE-M3 embeddings + ChromaDB per-domain knowledge bases
- 🇺🇦 **Ukrainian-first** — Native support via Silero `v4_uk` voices
- 📊 **Observable** — Prometheus + Grafana dashboards
- 🐳 **Self-hosted** — Single `docker compose up` to deploy everything
- 🆓 **Open-source** — All components MIT-licensed, no paid APIs

## 🏗️ Architecture

```
┌──────────────────────────────────────────────────────────────────┐
│                       Frontend (Next.js)                          │
│                    http://localhost:3000                          │
└───────────────────────────┬──────────────────────────────────────┘
                            │
                            ▼
┌──────────────────────────────────────────────────────────────────┐
│                   Backend API (FastAPI)                           │
│                    http://localhost:8000                          │
│            /api/v1/chat/ws · /api/v1/tickets · /auth             │
└──┬──────────┬────────────┬────────────┬─────────────┬────────────┘
   │          │            │            │             │
   ▼          ▼            ▼            ▼             ▼
┌──────┐  ┌──────┐     ┌──────┐    ┌─────────┐  ┌─────────────┐
│ STT  │  │ TTS  │     │Avatar│    │Orchestr.│  │   LLM       │
│:8002 │  │:8003 │     │:8001 │    │  :8000  │  │ (Ollama)    │
│WS    │  │Silero│     │LiveP.│    │  A2A    │  │  :8004      │
└──────┘  └──────┘     └──────┘    └────┬────┘  └─────────────┘
                                       │
        ┌──────────────┬───────────────┼──────────────┬──────────┐
        ▼              ▼               ▼              ▼          ▼
   ┌────────┐    ┌──────────┐    ┌──────────┐   ┌────────┐  ┌──────┐
   │  FAQ   │    │ Admission│    │ Faculty  │   │ Career │  │ Docs │
   │ :8101  │    │  :8102   │    │  :8103   │   │ :8104  │  │:8105 │
   └────────┘    └──────────┘    └──────────┘   └────────┘  └──────┘
        │              │               │              │          │
        └──────────────┴───────────────┴──────────────┴──────────┘
                                │
                          ┌──────────┐
                          │ ChromaDB │ ← BGE-M3 embeddings
                          │  RAG KB  │
                          └──────────┘
```

## 🚀 Quick Start

### Prerequisites

- Ubuntu 22.04+ (or any Linux with NVIDIA driver)
- Docker 24+ with `nvidia-container-toolkit`
- 16GB GPU (RTX 3060+)
- 32GB RAM
- 100GB free disk

### 1. Clone & configure

```bash
git clone <repo>
cd Agent_consultant
cp .env.example .env
# Edit .env: set POSTGRES_PASSWORD, JWT_SECRET, etc.
```

### 2. Start everything

```bash
# Start all services
docker compose up -d

# Watch logs
docker compose logs -f orchestrator

# Wait for services to be healthy
make status
```

### 3. Pull AI models

```bash
# Pull Llama 3.1 8B (4.9GB) and create consultant-uk
make pull-models
```

### 4. Open the UI

- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000/docs
- **Orchestrator (A2A)**: http://localhost:8000/.well-known/agent.json
- **Grafana**: http://localhost:3001 (admin / `${GRAFANA_PASSWORD}`)

## 📦 Services

| Service | Port | Description |
|---------|------|-------------|
| **frontend** | 3000 | Next.js UI |
| **backend** | 8000 | FastAPI REST + WebSocket |
| **orchestrator** | 8000 | A2A multi-agent coordinator |
| **llm-service** | 8004 | Ollama (Llama 3.1 8B) |
| **stt-service** | 8002 | Faster-Whisper large-v3 |
| **tts-service** | 8003 | Silero v4_uk |
| **avatar-service** | 8001 | LivePortrait + WebRTC |
| **faq-agent** | 8101 | FAQ specialist |
| **admission-agent** | 8102 | Admission specialist |
| **faculty-agent** | 8103 | Faculty specialist |
| **career-agent** | 8104 | Career specialist |
| **documents-agent** | 8105 | Documents specialist |
| **embedding-service** | 8006 | BGE-M3 |
| **chromadb** | 8000 | Vector DB |
| **postgres** | 5432 | Main DB |
| **redis** | 6379 | Cache + sessions |
| **nginx** | 80/443 | Reverse proxy |
| **prometheus** | 9090 | Metrics |
| **grafana** | 3001 | Dashboards |

## 🛠️ Common Commands

```bash
# Build all images
make build

# Start
make up

# Stop
make down

# Logs for specific service
make logs SERVICE=orchestrator

# Open shell in service
make shell-backend

# Pull models
make pull-models

# Ingest knowledge base
make ingest-kb

# Run all tests
make test

# Run E2E tests
make test-e2e

# Health check
make health

# Backup
make backup

# GPU status
make gpu-status
```

## 📚 Documentation

| Doc | Description |
|-----|-------------|
| [docs/01-architecture.md](docs/01-architecture.md) | System architecture |
| [docs/02-tech-stack.md](docs/02-tech-stack.md) | Technology choices |
| [docs/03-data-model.md](docs/03-data-model.md) | Database schema |
| [docs/04-api-spec.md](docs/04-api-spec.md) | API reference |
| [docs/05-agents.md](docs/05-agents.md) | Agent design |
| [docs/06-avatar.md](docs/06-avatar.md) | Avatar pipeline |
| [docs/07-deployment.md](docs/07-deployment.md) | Deployment guide |
| [docs/08-monitoring.md](docs/08-monitoring.md) | Monitoring setup |
| [docs/09-infrastructure.md](docs/09-infrastructure.md) | Infrastructure details |
| [docs/10-a2a-protocol-details.md](docs/10-a2a-protocol-details.md) | A2A protocol |

## 🧪 Development

### Project structure

```
Agent_consultant/
├── backend/          # FastAPI backend (57 files)
├── llm-service/      # Ollama + OpenAI-compat (23 files)
├── stt-service/      # Faster-Whisper (20 files)
├── tts-service/      # Silero TTS (20 files)
├── avatar-service/   # LivePortrait (30 files)
├── agents-service/   # A2A multi-agent (65 files)
├── frontend/         # Next.js UI (47 files)
├── tests/            # Integration tests
├── docs/             # Architecture docs
├── scripts/          # Utility scripts
├── monitoring/       # Prometheus + Grafana
├── docker-compose.yml
├── Makefile
├── .env.example
└── README.md
```

### Run a single service in dev mode

```bash
# Backend with hot-reload
cd backend
pip install -r requirements.txt
uvicorn main:app --reload --port 8000

# Frontend
cd frontend
npm install
npm run dev
```

### Adding a new specialist agent

1. Copy `agents-service/agents/faq/` to `agents-service/agents/<name>/`
2. Update `agent.py`, `card.py`, `system_prompt.py`
3. Add entry to `agents/orchestrator/config.py → SPECIALIST_AGENTS`
4. Add service to `docker-compose.yml`
5. Add tests to `agents-service/tests/`

## 🔐 Security

- All internal services use `X-Internal-Token` header
- JWT auth for user-facing endpoints
- HTTPS via Let's Encrypt (production) or self-signed (dev)
- Rate limiting via Nginx
- CORS configured per-environment

## 🐛 Troubleshooting

### GPU not detected

```bash
# Check NVIDIA runtime
docker run --rm --gpus all nvidia/cuda:12.2.0-base-ubuntu22.04 nvidia-smi
# Install nvidia-container-toolkit if missing
```

### Model not loading

```bash
make pull-models
# or manually:
docker compose exec ollama ollama pull llama3.1:8b-instruct-q5_K_M
```

### ChromaDB collection missing

```bash
docker compose exec agents-service python -m shared.kb_ingest
```

### Frontend can't reach backend

Check `NEXT_PUBLIC_BACKEND_URL` in `.env` and Nginx config.

## 📊 Performance

- **End-to-end latency**: ~1.5s (text), ~2.5s (with TTS+avatar)
- **Avatar RTF**: 0.3-0.5 (faster than real-time on RTX 3080)
- **Concurrent users**: 50-100 on single GPU
- **TTS first-byte**: <300ms
- **STT first-byte**: <500ms

## 🤝 Contributing

1. Fork the repo: https://github.com/sergiyburchenko-dotcom/ai-consultant/fork
2. Create a feature branch (`git checkout -b feat/amazing`)
3. Commit (`git commit -m 'feat: amazing thing'`)
4. Push (`git push origin feat/amazing`)
5. Open a Pull Request: https://github.com/sergiyburchenko-dotcom/ai-consultant/compare

## 🔗 Links

- 📦 Repository: https://github.com/sergiyburchenko-dotcom/ai-consultant
- 🐛 Issues: https://github.com/sergiyburchenko-dotcom/ai-consultant/issues
- 💬 Discussions: https://github.com/sergiyburchenko-dotcom/ai-consultant/discussions
- 📋 Projects: https://github.com/sergiyburchenko-dotcom/ai-consultant/projects

## 📄 License

MIT — see [LICENSE](LICENSE)
