# Backend - AI Avatar Consultant

> FastAPI backend з A2A multi-agent architecture

## Структура

```
backend/
├── main.py                  # FastAPI app entry point
├── core/                    # Config, security, logging, exceptions
│   ├── config.py            # Pydantic settings
│   ├── security.py          # JWT, password hashing
│   ├── logging.py           # Structured logging
│   └── exceptions.py        # Custom exceptions
│
├── db/                      # Database setup
│   ├── database.py          # SQLAlchemy async engine
│   └── redis.py             # Redis client + cache
│
├── models/                  # SQLAlchemy ORM models
│   ├── university.py
│   ├── faculty.py
│   ├── specialty.py
│   ├── admission_rule.py
│   ├── user.py
│   ├── session.py
│   ├── conversation.py
│   ├── message.py
│   ├── agent_task.py
│   ├── ticket.py
│   ├── kb_document.py
│   └── analytics_event.py
│
├── schemas/                 # Pydantic schemas (request/response)
│   ├── base.py
│   ├── user.py
│   ├── chat.py
│   ├── university.py
│   └── ticket.py
│
├── services/                # HTTP clients to other services
│   ├── base_client.py       # Base HTTP client з retry
│   ├── llm_client.py        # LLM (Ollama)
│   ├── stt_client.py        # STT (Whisper)
│   ├── tts_client.py        # TTS (Silero)
│   ├── avatar_client.py     # Avatar (LivePortrait)
│   └── orchestrator_client.py # A2A Orchestrator
│
├── api/                     # API endpoints
│   ├── dependencies.py      # Auth dependencies
│   └── v1/
│       ├── __init__.py      # Router aggregator
│       └── endpoints/
│           ├── health.py
│           ├── auth.py
│           ├── chat.py      # REST + WebSocket
│           ├── university.py
│           └── tickets.py
│
├── middleware/
│   └── request_logging.py
│
├── alembic/                 # DB migrations
│   ├── env.py
│   └── versions/
│       └── 0001_initial.py
│
└── tests/                   # Pytest
    ├── conftest.py
    ├── test_core.py
    └── test_api.py
```

## API Endpoints

### Health
- `GET /` — root info
- `GET /health` — simple health
- `GET /api/v1/health/` — detailed health (all services)
- `GET /api/v1/health/live` — liveness probe
- `GET /api/v1/health/ready` — readiness probe

### Auth
- `POST /api/v1/auth/register` — register
- `POST /api/v1/auth/login` — login
- `POST /api/v1/auth/refresh` — refresh token
- `POST /api/v1/auth/logout` — logout
- `GET /api/v1/auth/me` — current user

### Chat
- `POST /api/v1/chat/` — send message (REST)
- `WS /api/v1/chat/ws` — chat WebSocket (streaming)

### University
- `GET /api/v1/universities/` — list
- `GET /api/v1/universities/{id}` — detail
- `GET /api/v1/universities/{id}/faculties` — faculties
- `GET /api/v1/universities/{id}/specialties` — specialties
- `GET /api/v1/universities/specialties/{id}` — specialty detail

### Tickets
- `POST /api/v1/tickets/` — create
- `GET /api/v1/tickets/` — list
- `GET /api/v1/tickets/{id}` — detail
- `PATCH /api/v1/tickets/{id}` — update (admin)

## WebSocket Protocol

### Client → Server
```json
{
  "type": "message",
  "message": "Як вступити на ІТ?",
  "conversation_id": "uuid",
  "stream": true,
  "language": "uk",
  "generate_avatar": true
}
```

### Server → Client (streaming)
```json
{ "type": "session", "session_id": "..." }
{ "type": "start", "conversation_id": "..." }
{ "type": "content", "content": "Для вступу..." }
{ "type": "audio", "audio_url": "..." }
{ "type": "video", "video_url": "..." }
{ "type": "sources", "sources": [...] }
{ "type": "end", "message_id": "...", "agent_type": "admission" }
```

## Локальний запуск

```bash
# Створити venv
python -m venv venv
source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate   # Windows

# Встановити залежності
pip install -r requirements.txt

# Створити .env
cp .env.example .env
# Відредагувати .env (DB, Redis, etc.)

# Запустити міграції
alembic upgrade head

# Запустити dev server
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

API: http://localhost:8000
Docs: http://localhost:8000/docs

## Docker

```bash
# Build
docker build -t ai-consultant-backend ./backend

# Run
docker run -p 8000:8000 --env-file .env ai-consultant-backend
```

## Тестування

```bash
# Всі тести
pytest tests/ -v

# З coverage
pytest tests/ -v --cov=. --cov-report=html

# Один файл
pytest tests/test_api.py -v
```

## Міграції

```bash
# Створити нову міграцію
alembic revision --autogenerate -m "description"

# Застосувати
alembic upgrade head

# Відкотити
alembic downgrade -1

# Історія
alembic history
```

## Лінтинг та форматування

```bash
# Black
black .

# isort
isort .

# Ruff
ruff check .
ruff check . --fix

# Mypy
mypy .
```

## Змінні оточення

Основні env vars (повний список у `/.env.example`):

- `POSTGRES_*` — PostgreSQL
- `REDIS_*` — Redis
- `JWT_SECRET` — JWT signing key
- `LLM_SERVICE_URL` — LLM service URL
- `STT_SERVICE_URL` — STT service URL
- `TTS_SERVICE_URL` — TTS service URL
- `AVATAR_SERVICE_URL` — Avatar service URL
- `ORCHESTRATOR_URL` — A2A orchestrator URL
