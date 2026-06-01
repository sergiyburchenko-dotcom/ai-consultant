# LLM Service

> FastAPI wrapper для Ollama з OpenAI-compatible API

## Що це

LLM Service — це FastAPI обгортка навколо [Ollama](https://ollama.com/), що надає:

- **OpenAI-compatible API** для chat, completions, embeddings
- **Streaming responses** (SSE)
- **Auto model management** (pull, create, preload)
- **Custom Modelfile** для українськомовного консультанта
- **Token usage tracking**
- **Multi-model support** (основна + fallback моделі)

## Структура

```
llm-service/
├── main.py                      # FastAPI app
├── start.sh                     # Init + startup script
├── Dockerfile
├── requirements.txt
├── .env.example
│
├── core/
│   ├── config.py                # Settings
│   ├── logging.py
│   └── exceptions.py
│
├── services/
│   ├── ollama_client.py         # Ollama HTTP client
│   └── model_manager.py         # Auto-download, create custom
│
├── models/
│   └── schemas.py               # OpenAI-compatible Pydantic schemas
│
├── api/
│   └── endpoints/
│       ├── models.py            # /v1/models (CRUD, pull, copy)
│       ├── chat.py              # /v1/chat/completions
│       ├── completions.py       # /v1/completions + /v1/generate
│       └── embeddings.py        # /v1/embeddings
│
└── tests/
```

## API Endpoints

### OpenAI-compatible

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/v1/chat/completions` | POST | Chat completions (GPT-style) |
| `/v1/completions` | POST | Text completions (legacy) |
| `/v1/embeddings` | POST | Text embeddings |
| `/v1/models` | GET | List models |
| `/v1/models/{id}` | GET | Model info |
| `/v1/models/{id}/pull` | POST | Pull model (streaming) |
| `/v1/models/{id}/copy` | POST | Copy model |
| `/v1/models/{id}/preload` | POST | Preload to GPU |
| `/v1/models/{id}/unload` | POST | Unload from GPU |

### Custom (internal)

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/v1/generate` | POST | Custom generate (Ollama-style) |
| `/health` | GET | Detailed health |
| `/health/health` | GET | Health with model info |
| `/` | GET | API root |

## Приклади використання

### Chat completion (OpenAI-style)
```python
import openai

client = openai.OpenAI(
    api_key="ollama",  # any value
    base_url="http://localhost:8004/v1",
)

response = client.chat.completions.create(
    model="consultant-uk",
    messages=[
        {"role": "system", "content": "Ти корисний асистент."},
        {"role": "user", "content": "Як вступити на ІТ-спеціальність?"},
    ],
    temperature=0.7,
    max_tokens=500,
)

print(response.choices[0].message.content)
```

### Streaming chat
```python
stream = client.chat.completions.create(
    model="consultant-uk",
    messages=[{"role": "user", "content": "Розкажи про факультети"}],
    stream=True,
)

for chunk in stream:
    if chunk.choices[0].delta.content:
        print(chunk.choices[0].delta.content, end="")
```

### Embeddings
```python
response = client.embeddings.create(
    model="bge-m3",
    input=["текст для ембедінгу", "інший текст"],
)
vectors = [d.embedding for d in response.data]
```

### cURL examples
```bash
# Chat
curl http://localhost:8004/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "consultant-uk",
    "messages": [{"role": "user", "content": "Привіт!"}]
  }'

# Streaming
curl http://localhost:8004/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "consultant-uk",
    "messages": [{"role": "user", "content": "Привіт!"}],
    "stream": true
  }'

# List models
curl http://localhost:8004/v1/models

# Pull model
curl -X POST http://localhost:8004/v1/models/llama3.1:8b-instruct-q5_K_M/pull
```

## Custom Model: consultant-uk

Сервіс автоматично створює кастомну модель `consultant-uk` з налаштуваннями:

- **Base model**: `llama3.1:8b-instruct-q5_K_M`
- **System prompt**: спеціалізований для AI-консультанта університету
- **Parameters**:
  - temperature: 0.7
  - top_p: 0.9
  - top_k: 40
  - num_ctx: 8192
  - repeat_penalty: 1.1
  - num_gpu: 33 (full GPU offload)
- **Template**: Llama 3 chat format

Modelfile генерується в `services/model_manager.py`.

## Запуск

### Локально
```bash
cd llm-service
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env

# Переконайтесь, що Ollama запущений
ollama serve

# Запустити
uvicorn main:app --host 0.0.0.0 --port 8004 --reload
```

### Docker
```bash
docker build -t ai-consultant-llm ./llm-service
docker run -p 8004:8004 --gpus all -v ollama-data:/root/.ollama ai-consultant-llm
```

### Docker Compose
```bash
make up
```

Сервіс автоматично:
1. Зачекає на Ollama
2. Завантажить `llama3.1:8b-instruct-q5_K_M` (якщо немає)
3. Створить кастомну модель `consultant-uk`
4. Завантажить її в GPU memory
5. Запустить API

## Тестування

```bash
# Перевірити підключення до Ollama
curl http://localhost:11434/api/tags

# Перевірити LLM service
curl http://localhost:8004/health

# Список моделей
curl http://localhost:8004/v1/models

# Простий тест
curl http://localhost:8004/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "consultant-uk",
    "messages": [{"role": "user", "content": "Привіт!"}]
  }'
```

### Pytest
```bash
pytest tests/ -v
```

## Моніторинг

- **Health check**: `GET /health` (return 200)
- **Detailed health**: `GET /health/health` (info про Ollama, models)
- **Logs**: `logs/llm-service.log`

## Продуктивність

| Metric | Value |
|--------|-------|
| First token latency | 0.3-0.8s |
| 100 tokens generation | 2-4s |
| Concurrent requests | 4 (OLLAMA_NUM_PARALLEL) |
| GPU memory (8B Q5_K_M) | 5-6 GB |
| Context length | 8192 tokens |

## Підтримувані моделі

Будь-яка модель з [Ollama Library](https://ollama.com/library):

- **Llama 3.1 8B Instruct** (рекомендовано для української)
- **Mistral 7B Instruct** (backup)
- **Phi-3 Mini** (легка)
- **Qwen 2.5 7B** (хороша для CJK + українська)
- **BGE-M3** (embeddings)
- **Nomic Embed** (embeddings)

Для додавання нової моделі:
```bash
curl -X POST http://localhost:8004/v1/models/llama3.1:8b-instruct-q5_K_M/pull
```

## Troubleshooting

### Ollama недоступний
```
ollama_unavailable
```
- Перевірте, що Ollama запущений: `ollama serve`
- Перевірте URL: `echo $OLLAMA_HOST`

### Модель не знайдена
```
model_not_found
```
- Завантажте: `curl -X POST http://localhost:8004/v1/models/<model>/pull`

### GPU не використовується
- Перевірте `LLM_GPU_LAYERS` (0 = CPU, 33+ = full GPU)
- Перевірте NVIDIA runtime в Docker
