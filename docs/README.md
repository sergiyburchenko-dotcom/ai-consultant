# AI Avatar Consultant - Детальна Специфікація Проекту

> Багатоагентна система реального часу з AI-аватаром для консультації абітурієнтів університету

## 📋 Зміст Документації

| № | Документ | Опис |
|---|----------|------|
| 01 | [Архітектура системи](./01-architecture-overview.md) | Загальна архітектура, компоненти, потоки даних |
| 02 | [A2A протокол та Google ADK](./02-a2a-protocol.md) | Multi-agent система, комунікація між агентами |
| 03 | [LivePortrait Avatar Service](./03-avatar-service.md) | Real-time talking head, WebRTC streaming |
| 04 | [LLM Service (Ollama)](./04-llm-service.md) | Мовна модель, prompt engineering, UA підтримка |
| 05 | [STT/TTS Services](./05-stt-tts-services.md) | Розпізнавання та синтез мовлення |
| 06 | [Backend API (FastAPI)](./06-backend-api.md) | REST API, WebSocket, orchestration |
| 07 | [Frontend (Next.js)](./07-frontend.md) | Web UI, WebRTC client, UX |
| 08 | [Knowledge Base та Vector DB](./08-knowledge-base.md) | RAG система, embeddings, пошук |
| 09 | [Infrastructure (Docker Compose)](./09-infrastructure.md) | Deployment, networking, monitoring |

---

## 🎯 Цілі Проекту

### Основні
- 🤖 Real-time AI-аватар з lip-sync для консультації абітурієнтів
- 💬 Багатоагентна архітектура з A2A протоколом
- 🇺🇦 Повна підтримка української мови
- 🎓 Спеціалізовані агенти для різних категорій питань

### Технічні
- ⚡ Latency від питання до відповіді: < 2 секунди
- 📈 Concurrent users: 10-20 одночасно
- 🆓 100% open-source та безкоштовне ПЗ
- 🖥️ Повне self-hosted рішення

---

## 🏗️ Архітектура Високого Рівня

```
┌──────────────────────────────────────────────────────────────────┐
│                         END USERS                                │
│                    Web Browser / Mobile                          │
└──────────────────────────────────────────────────────────────────┘
                              │
                              │ HTTPS / WebRTC
                              ▼
┌──────────────────────────────────────────────────────────────────┐
│                    NGINX (Reverse Proxy)                         │
│                     SSL + Rate Limiting                          │
└──────────────────────────────────────────────────────────────────┘
                              │
        ┌─────────────────────┼─────────────────────┐
        │                     │                     │
        ▼                     ▼                     ▼
┌───────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   Frontend    │    │  Backend API     │    │  Avatar Service │
│  (Next.js)    │    │  (FastAPI)       │    │  (LivePortrait) │
│   Port 3000   │    │   Port 8000      │    │   Port 8001     │
└───────────────┘    └──────────────────┘    └─────────────────┘
                              │
        ┌─────────────────────┼─────────────────────┐
        │                     │                     │
        ▼                     ▼                     ▼
┌───────────────┐    ┌──────────────────┐    ┌─────────────────┐
│  LLM Service  │    │  STT/TTS         │    │  Vector DB      │
│  (Ollama)     │    │  (Whisper/Silero)│    │  (ChromaDB)     │
│  Port 11434   │    │  Port 8002-8003  │    │  Port 8006      │
└───────────────┘    └──────────────────┘    └─────────────────┘
```

---

## 💻 Системні Вимоги

| Компонент | Мінімум | Рекомендовано |
|-----------|---------|---------------|
| **OS** | Ubuntu 22.04 LTS | Ubuntu 24.04 LTS |
| **CPU** | 8 cores | 16+ cores (i9/Ryzen 9) |
| **RAM** | 32 GB | 128 GB |
| **GPU** | NVIDIA 8GB VRAM | NVIDIA 16GB+ VRAM (RTX 4080/A4000) |
| **Storage** | 100 GB SSD | 500 GB NVMe SSD |
| **Network** | 100 Mbps | 1 Gbps |

---

## 🛠️ Технологічний Стек

| Layer | Technology | Version | License |
|-------|-----------|---------|---------|
| **Container** | Docker + Docker Compose | 24+ | Apache 2.0 |
| **Reverse Proxy** | Nginx | 1.24+ | BSD |
| **Frontend** | Next.js | 14+ | MIT |
| **Backend** | FastAPI | 0.110+ | MIT |
| **Agent Framework** | Google ADK | Latest | Apache 2.0 |
| **A2A Protocol** | a2a-sdk | 1.0+ | Apache 2.0 |
| **LLM** | Ollama + Llama 3.1 | Latest | MIT |
| **STT** | Faster-Whisper | 1.0+ | MIT |
| **TTS** | Silero TTS | 4.0+ | MIT |
| **Embeddings** | BGE-M3 | Latest | MIT |
| **Vector DB** | ChromaDB | 0.4+ | Apache 2.0 |
| **Database** | PostgreSQL | 15+ | PostgreSQL |
| **Cache** | Redis | 7+ | BSD |
| **Avatar** | LivePortrait | Latest | Apache 2.0 |
| **WebRTC** | aiortc | 1.6+ | BSD |

---

## 📊 Розподіл Ресурсів (128GB RAM, 16GB GPU)

### GPU (16GB VRAM)
| Service | VRAM | Priority |
|---------|------|----------|
| LivePortrait | 4 GB | High |
| Ollama (Llama 3.1 8B) | 6 GB | High |
| Faster-Whisper large-v3 | 3 GB | Medium |
| BGE-M3 | 2 GB | Low |
| **Total** | **15 GB** | ✓ |

### RAM (128 GB)
| Service | RAM |
|---------|-----|
| OS + Docker | 4 GB |
| Backend services | 8 GB |
| ChromaDB | 2 GB |
| Redis | 2 GB |
| PostgreSQL | 1 GB |
| Models cache | 16 GB |
| Buffer | 95 GB |
| **Total used** | **~33 GB** |

---

## 🚀 Швидкий Старт

```bash
# 1. Клонувати репозиторій
git clone <repo-url> ai-avatar-consultant
cd ai-avatar-consultant

# 2. Налаштувати environment
cp .env.example .env
nano .env  # відредагувати значення

# 3. Завантажити моделі
make pull-models

# 4. Ініціалізувати knowledge base
make init-knowledge

# 5. Запустити всі сервіси
docker-compose up -d

# 6. Перевірити статус
docker-compose ps

# 7. Відкрити в браузері
open http://localhost:3000
```

---

## 📁 Структура Проекту

```
ai-avatar-consultant/
├── docs/                          # Документація
│   ├── 01-architecture-overview.md
│   ├── 02-a2a-protocol.md
│   ├── 03-avatar-service.md
│   ├── 04-llm-service.md
│   ├── 05-stt-tts-services.md
│   ├── 06-backend-api.md
│   ├── 07-frontend.md
│   ├── 08-knowledge-base.md
│   └── 09-infrastructure.md
├── docker-compose.yml
├── .env.example
├── Makefile
├── nginx/
├── frontend/                      # Next.js
├── backend/                       # FastAPI + Google ADK
│   ├── agents/
│   │   ├── orchestrator.py
│   │   └── specialists/
│   ├── a2a/
│   ├── services/
│   ├── knowledge/
│   └── api/
├── avatar-service/                # LivePortrait
├── llm-service/                   # Ollama wrapper
├── stt-service/                   # Faster-Whisper
├── tts-service/                   # Silero TTS
├── vector-db-service/             # ChromaDB
├── scripts/
└── data/                          # Knowledge base markdown files
```

---

## 📈 Roadmap

| Phase | Опис | Тривалість |
|-------|------|------------|
| **Phase 1** | Foundation: Setup, LLM, TTS, basic chat | 2 тижні |
| **Phase 2** | Knowledge Base: RAG, vector DB | 1 тиждень |
| **Phase 3** | Multi-Agent: Google ADK, A2A protocol | 2 тижні |
| **Phase 4** | Avatar: LivePortrait, WebRTC | 2 тижні |
| **Phase 5** | Voice Pipeline: STT, real-time | 1 тиждень |
| **Phase 6** | UI/UX + Deploy | 2 тижні |
| **Total** | | **10 тижнів** |

---

## 📄 Ліцензія

MIT License - див. [LICENSE](../LICENSE)

---

## 👥 Команда

- **Project Lead**: [Your Name]
- **AI/ML Engineer**: [Name]
- **Backend Developer**: [Name]
- **Frontend Developer**: [Name]
- **DevOps**: [Name]

---

**Версія документації**: 1.0  
**Останнє оновлення**: 01.06.2026
