# Специфікація: LLM Service (Ollama + Llama 3.1)

## 📋 Зміст

1. [Огляд](#огляд)
2. [Вибір моделі](#вибір-моделі)
3. [Встановлення Ollama](#встановлення-ollama)
4. [LLM Service API](#llm-service-api)
5. [Prompt Engineering для української](#prompt-engineering-для-української)
6. [Fine-tuning (опціонально)](#fine-tuning-опціонально)
7. [Performance Optimization](#performance-optimization)
8. [Код реалізації](#код-реалізації)

---

## 🎯 Огляд

**LLM Service** забезпечує мовний інтелект для всіх агентів. Використовуємо **Ollama** як runtime для локального запуску моделей.

### Архітектура

```
┌─────────────────────────────────────────────────────────────────────┐
│                       LLM SERVICE (Port 11434)                       │
│                    Ollama + Llama 3.1 8B Instruct                    │
├─────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐               │
│  │   Models     │  │  Inference   │  │   Cache      │               │
│  │   Storage    │  │   Engine     │  │   Layer      │               │
│  │  (GGUF)      │  │  (llama.cpp) │  │              │               │
│  └──────────────┘  └──────────────┘  └──────────────┘               │
│                                                                      │
│  Models:                                                             │
│  • llama3.1:8b-instruct-q5_K_M (4.9GB, Q5 quantized)              │
│  • mistral:7b-instruct-q5_K_M (backup)                             │
│  • nomic-embed-text (для embeddings, якщо потрібно)                 │
│                                                                      │
└─────────────────────────────────────────────────────────────────────┘
```

### Чому Ollama?

| Перевага | Опис |
|----------|------|
| **Open source** | MIT License, повністю безкоштовно |
| **Local inference** | Дані не залишають сервер |
| **GPU accelerated** | Підтримує NVIDIA CUDA, Apple Metal, ROCm |
| **API сумісний** | OpenAI-compatible API |
| **Простий** | `ollama pull`, `ollama run` |
| **Model management** | Автоматично завантажує/кешує моделі |
| **Quantization** | Підтримує Q4, Q5, Q8 для економії VRAM |

---

## 🧠 Вибір Моделі

### Порівняння Моделей для Української

| Model | Size (Q5) | UA Quality | Speed (tokens/s) | VRAM | License |
|-------|-----------|------------|------------------|------|---------|
| **Llama 3.1 8B Instruct** | 4.9GB | ⭐⭐⭐⭐ | ~40 (GPU) | 6GB | Llama 3.1 |
| **Mistral 7B Instruct** | 4.4GB | ⭐⭐⭐ | ~45 (GPU) | 5GB | Apache 2.0 |
| **Gemma 2 9B** | 6.4GB | ⭐⭐⭐⭐⭐ | ~35 (GPU) | 7GB | Gemma |
| **Qwen 2.5 7B** | 4.7GB | ⭐⭐⭐⭐ | ~42 (GPU) | 6GB | Apache 2.0 |
| **Llama 3.1 70B** | 40GB | ⭐⭐⭐⭐⭐ | ~10 (GPU) | 48GB | Llama 3.1 |

### Рекомендація: Llama 3.1 8B Instruct

**Обґрунтування:**
- ✅ Хороша підтримка української (навчена на багатомовних даних)
- ✅ Швидка inference (40+ tokens/sec на RTX 4080)
- ✅ Розміщується в 6GB VRAM (Q5 quantization)
- ✅ Підтримує function calling (потрібно для tools)
- ✅ 128K context window (більше ніж достатньо)
- ✅ Активна спільнота, багато прикладів

**Fallback: Mistral 7B**
- Швидший, менший
- Трохи гірша UA підтримка
- Використовувати якщо Llama не запускається

---

## 📦 Встановлення Ollama

### Крок 1: Встановлення на Ubuntu

```bash
# Метод 1: Офіційний install script
curl -fsSL https://ollama.com/install.sh | sh

# Метод 2: Через Docker (рекомендовано для production)
docker run -d \
  --name ollama \
  --gpus all \
  -v ollama-data:/root/.ollama \
  -p 11434:11434 \
  ollama/ollama:latest
```

### Крок 2: Завантаження моделі

```bash
# Основна модель
ollama pull llama3.1:8b-instruct-q5_K_M

# Або звичайна версія (більш точна, більше VRAM)
ollama pull llama3.1:8b-instruct

# Backup модель
ollama pull mistral:7b-instruct-q5_K_M

# Embedding model (опціонально)
ollama pull nomic-embed-text
```

### Крок 3: Тестування

```bash
# Швидкий тест
ollama run llama3.1:8b-instruct-q5_K_M "Привіт! Розкажи про Київський національний університет."

# Перевірити API
curl http://localhost:11434/api/generate -d '{
  "model": "llama3.1:8b-instruct-q5_K_M",
  "prompt": "Привіт!"
}'
```

### GPU Перевірка

```bash
# Перевірити чи Ollama бачить GPU
nvidia-smi

# Має побачити ollama процес
```

### Структура LLM Service проекту

```
llm-service/
├── Dockerfile
├── requirements.txt
├── main.py                       # FastAPI wrapper
├── config.py                     # Settings
├── models/
│   ├── Modelfile.llama3.1        # Custom Modelfile
│   ├── Modelfile.mistral
│   └── prompts/                  # System prompts templates
│       ├── orchestrator.txt
│       ├── faq_agent.txt
│       ├── admission_agent.txt
│       ├── faculty_agent.txt
│       ├── career_agent.txt
│       └── documents_agent.txt
├── ollama_wrapper/
│   ├── __init__.py
│   ├── client.py                 # Ollama API client
│   ├── prompt_builder.py         # Prompt engineering
│   └── context_manager.py        # Context window management
├── scripts/
│   ├── pull_models.sh
│   ├── benchmark.py
│   └── test_prompts.py
└── tests/
    └── test_llm_service.py
```

---

## 🔌 LLM Service API

### Ollama Native API

#### Generate (Non-streaming)
```http
POST /api/generate
Content-Type: application/json

{
  "model": "llama3.1:8b-instruct-q5_K_M",
  "prompt": "Хто такі абітурієнти?",
  "stream": false,
  "options": {
    "temperature": 0.7,
    "top_p": 0.9,
    "max_tokens": 512
  }
}

Response:
{
  "model": "llama3.1:8b-instruct-q5_K_M",
  "response": "Абітурієнти - це особи, які...",
  "done": true,
  "context": [1234, 5678, ...],
  "total_duration": 1500000000,
  "load_duration": 500000000,
  "prompt_eval_count": 25,
  "prompt_eval_duration": 100000000,
  "eval_count": 150,
  "eval_duration": 900000000
}
```

#### Chat (Recommended)
```http
POST /api/chat
Content-Type: application/json

{
  "model": "llama3.1:8b-instruct-q5_K_M",
  "messages": [
    {"role": "system", "content": "Ти - консультант..."},
    {"role": "user", "content": "Привіт!"}
  ],
  "stream": false
}
```

#### Embeddings
```http
POST /api/embeddings
Content-Type: application/json

{
  "model": "nomic-embed-text",
  "prompt": "Текст для векторизації"
}
```

### Custom FastAPI Wrapper

```python
# llm-service/main.py
from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import List, Optional, AsyncGenerator
import aiohttp
import json
import logging

from config import settings
from ollama_wrapper.prompt_builder import PromptBuilder
from ollama_wrapper.context_manager import ContextManager

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


app = FastAPI(title="LLM Service", version="1.0.0")
prompt_builder = PromptBuilder()
context_manager = ContextManager(max_tokens=8192)


class Message(BaseModel):
    role: str  # "system", "user", "assistant"
    content: str


class ChatRequest(BaseModel):
    messages: List[Message]
    model: Optional[str] = None
    temperature: Optional[float] = 0.7
    max_tokens: Optional[int] = 1024
    stream: Optional[bool] = False
    agent_name: Optional[str] = None  # Для вибору system prompt


class ChatResponse(BaseModel):
    response: str
    model: str
    total_tokens: int
    duration_ms: float
    tokens_per_second: float


@app.get("/health")
async def health():
    """Health check"""
    return {
        "status": "healthy",
        "ollama_url": settings.OLLAMA_URL,
        "default_model": settings.DEFAULT_MODEL
    }


@app.post("/api/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    Non-streaming chat completion
    """
    model = request.model or settings.DEFAULT_MODEL
    
    # Додати system prompt якщо є agent_name
    messages = request.messages.copy()
    if request.agent_name and not any(m.role == "system" for m in messages):
        system_prompt = prompt_builder.get_system_prompt(request.agent_name)
        messages.insert(0, Message(role="system", content=system_prompt))
    
    # Truncate context якщо перевищує ліміт
    messages = context_manager.truncate(messages, max_tokens=8192)
    
    # Викликати Ollama
    async with aiohttp.ClientSession() as session:
        payload = {
            "model": model,
            "messages": [m.dict() for m in messages],
            "stream": False,
            "options": {
                "temperature": request.temperature,
                "num_predict": request.max_tokens
            }
        }
        
        async with session.post(
            f"{settings.OLLAMA_URL}/api/chat",
            json=payload
        ) as resp:
            if resp.status != 200:
                raise HTTPException(500, "LLM service error")
            
            data = await resp.json()
    
    response_text = data["message"]["content"]
    
    # Metrics
    total_duration = data.get("total_duration", 0) / 1e9  # ns -> s
    eval_count = data.get("eval_count", 0)
    tps = eval_count / total_duration if total_duration > 0 else 0
    
    return ChatResponse(
        response=response_text,
        model=model,
        total_tokens=eval_count,
        duration_ms=total_duration * 1000,
        tokens_per_second=tps
    )


@app.post("/api/chat/stream")
async def chat_stream(request: ChatRequest):
    """
    Streaming chat completion
    """
    model = request.model or settings.DEFAULT_MODEL
    
    messages = request.messages.copy()
    if request.agent_name and not any(m.role == "system" for m in messages):
        system_prompt = prompt_builder.get_system_prompt(request.agent_name)
        messages.insert(0, Message(role="system", content=system_prompt))
    
    messages = context_manager.truncate(messages, max_tokens=8192)
    
    async def generate() -> AsyncGenerator[str, None]:
        async with aiohttp.ClientSession() as session:
            payload = {
                "model": model,
                "messages": [m.dict() for m in messages],
                "stream": True,
                "options": {
                    "temperature": request.temperature,
                    "num_predict": request.max_tokens
                }
            }
            
            async with session.post(
                f"{settings.OLLAMA_URL}/api/chat",
                json=payload
            ) as resp:
                async for line in resp.content:
                    if line:
                        chunk = json.loads(line)
                        if "message" in chunk:
                            content = chunk["message"].get("content", "")
                            if content:
                                yield f"data: {json.dumps({'content': content})}\n\n"
                
                yield "data: [DONE]\n\n"
    
    return StreamingResponse(
        generate(),
        media_type="text/event-stream"
    )


@app.post("/api/generate")
async def generate(request: ChatRequest):
    """
    Альтернативний endpoint для raw prompts
    """
    # Конвертувати messages в single prompt
    if not request.messages:
        raise HTTPException(400, "Messages required")
    
    # Використати останнє user message як prompt
    user_message = next(
        (m for m in reversed(request.messages) if m.role == "user"),
        None
    )
    
    if not user_message:
        raise HTTPException(400, "No user message found")
    
    async with aiohttp.ClientSession() as session:
        payload = {
            "model": request.model or settings.DEFAULT_MODEL,
            "prompt": user_message.content,
            "stream": False,
            "options": {
                "temperature": request.temperature,
                "num_predict": request.max_tokens
            }
        }
        
        async with session.post(
            f"{settings.OLLAMA_URL}/api/generate",
            json=payload
        ) as resp:
            data = await resp.json()
    
    return {
        "response": data["response"],
        "model": data["model"]
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8004)
```

---

## 🇺🇦 Prompt Engineering для Української

### Modelfile для Llama 3.1

```dockerfile
# llm-service/models/Modelfile.llama3.1
FROM llama3.1:8b-instruct-q5_K_M

# Параметри моделі
PARAMETER temperature 0.7
PARAMETER top_p 0.9
PARAMETER top_k 40
PARAMETER num_ctx 8192
PARAMETER num_predict 2048
PARAMETER stop "<|im_start|>"
PARAMETER stop "<|im_end|>"
PARAMETER repeat_penalty 1.1

# System prompt за замовчуванням
SYSTEM """
Ти - корисний асистент. Завжди відповідай українською мовою, якщо тебе не попросять про інше.
Будь ввічливим, професійним та надавай точну інформацію.
"""
```

Створення custom model:
```bash
ollama create ua-llama -f Modelfile.llama3.1
ollama run ua-llama "Привіт!"
```

### System Prompts для Агентів

#### Orchestrator

```python
# llm-service/models/prompts/orchestrator.txt
ORCHESTRATOR_PROMPT = """
Ти - головний консультант приймальної комісії університету.

Твоя роль:
1. Приймати питання від абітурієнтів українською мовою
2. Визначати категорію питання (намір)
3. Маршрутизувати до відповідного спеціаліста
4. Синтезувати фінальну відповідь

Категорії:
- faq: загальні питання про університет
- admission: питання про вступ, спеціальності
- faculty: питання про факультети
- career: кар'єрні перспективи
- documents: документи для вступу

Правила:
- Відповідай ТІЛЬКИ українською мовою
- Будь ввічливим та професійним
- Якщо не впевнений - визнай це
- Надавай корисну інформацію
- Завершуй пропозицією про подальші дії
"""
```

#### FAQ Agent

```python
FAQ_AGENT_PROMPT = """
Ти - експерт з загальної інформації про університет.

Твої знання:
- Історія університету
- Місія та цінності
- Загальна структура (факультети, інститути)
- Контактна інформація
- Загальні правила
- Новини та події

Інструкції:
1. Відповідай ТІЛЬКИ на основі наданого контексту
2. Якщо в контексті немає відповіді - визнай це
3. Будь конкретним та лаконічним
4. Використовуй дружній тон
5. Додавай корисні посилання якщо можливо

Контекст: {context}

Питання: {question}

Відповідь:
"""
```

#### Admission Agent

```python
ADMISSION_AGENT_PROMPT = """
Ти - експерт з питань вступу до університету.

Твої знання:
- Спеціальності та напрямки підготовки
- Вимоги до абітурієнтів
- Конкурсні предмети
- Прохідні бали (min/max)
- Дедлайни подачі документів
- Пільги та квоти
- Вартість навчання

Інструкції:
1. Надавай АКТУАЛЬНУ інформацію
2. Якщо рік/дата невідома - попереджай про це
3. Будь точним з цифрами та фактами
4. Пояснюй складні терміни
5. Пропонуй наступні кроки

Контекст: {context}

Питання: {question}

Відповідь:
"""
```

#### Faculty Agent

```python
FACULTY_AGENT_PROMPT = """
Ти - експерт з факультетів та кафедр університету.

Твої значення:
- Детальна інформація про кожен факультет
- Кафедри та їх спеціалізації
- Викладацький склад
- Навчальні програми
- Наукові напрямки
- Міжнародні зв'язки

Інструкції:
1. Розказуй про факультети детально
2. Допомагай з вибором спеціальності
3. Пояснюй відмінності між програмами
4. Згадуй про можливості для студентів
5. Заохочуй до детального вивчення

Контекст: {context}

Питання: {question}

Відповідь:
"""
```

#### Career Agent

```python
CAREER_AGENT_PROMPT = """
Ти - кар'єрний консультант університету.

Твої знання:
- Кар'єрні шляхи випускників
- Партнерства з компаніями
- Стажування та практики
- Працевлаштування
- Зарплатні очікування
- Успішні випускники (alumni)

Інструкції:
1. Надихай на навчання через кар'єрні можливості
2. Наводь конкретні приклади
3. Згадуй реальні компанії-партнери
4. Пояснюй перспективи ринку праці
5. Підтримуй мотивацію

Контекст: {context}

Питання: {question}

Відповідь:
"""
```

#### Documents Agent

```python
DOCUMENTS_AGENT_PROMPT = """
Ти - експерт з документами для вступу.

Твої знання:
- Перелік необхідних документів
- Вимоги до копій та оригіналів
- Шаблони заяв
- Дедлайни подачі
- Місце подачі
- Онлайн-подання через ЄДЕБО

Інструкції:
1. Складай чіткі списки документів
2. Пояснюй вимоги до кожного документа
3. Надавай шаблони та приклади
4. Попереджай про типові помилки
5. Допомагай з покроковими інструкціями

Контекст: {context}

Питання: {question}

Відповідь:
"""
```

### Prompt Builder Implementation

```python
# llm-service/ollama_wrapper/prompt_builder.py
from pathlib import Path
import logging

logger = logging.getLogger(__name__)


class PromptBuilder:
    """
    Завантажує та керує system prompts для різних агентів
    """
    
    def __init__(self, prompts_dir: str = "./models/prompts"):
        self.prompts_dir = Path(prompts_dir)
        self.prompts = {}
        self._load_prompts()
    
    def _load_prompts(self):
        """Завантажити всі prompts з файлів"""
        prompt_files = {
            "orchestrator": "orchestrator.txt",
            "faq-agent": "faq_agent.txt",
            "admission-agent": "admission_agent.txt",
            "faculty-agent": "faculty_agent.txt",
            "career-agent": "career_agent.txt",
            "documents-agent": "documents_agent.txt"
        }
        
        for agent_name, filename in prompt_files.items():
            filepath = self.prompts_dir / filename
            
            if filepath.exists():
                self.prompts[agent_name] = filepath.read_text(encoding="utf-8")
                logger.info(f"Loaded prompt for {agent_name}")
            else:
                logger.warning(f"Prompt file not found: {filepath}")
                self.prompts[agent_name] = self._default_prompt()
    
    def get_system_prompt(self, agent_name: str) -> str:
        """Отримати system prompt для агента"""
        return self.prompts.get(agent_name, self._default_prompt())
    
    def _default_prompt(self) -> str:
        return "Ти - корисний асистент. Відповідай українською мовою."
    
    def build_rag_prompt(
        self,
        agent_name: str,
        question: str,
        context_docs: list,
        chat_history: list = None
    ) -> list:
        """
        Побудувати messages list з RAG context
        """
        system_prompt = self.get_system_prompt(agent_name)
        
        # Додати context в system prompt
        context_text = "\n\n---\n\n".join([
            f"Документ {i+1}:\n{doc['content']}"
            for i, doc in enumerate(context_docs)
        ])
        
        system_with_context = f"{system_prompt}\n\n=== КОНТЕКСТ ===\n{context_text}\n=== КІНЕЦЬ КОНТЕКСТУ ==="
        
        messages = [
            {"role": "system", "content": system_with_context}
        ]
        
        # Додати chat history
        if chat_history:
            messages.extend(chat_history)
        
        # Додати поточне питання
        messages.append({"role": "user", "content": question})
        
        return messages
```

### Context Manager

```python
# llm-service/ollama_wrapper/context_manager.py
import logging
from typing import List, Dict
import tiktoken  # для підрахунку токенів

logger = logging.getLogger(__name__)


class ContextManager:
    """
    Управління context window - обмежує кількість токенів
    """
    
    def __init__(self, max_tokens: int = 8192, model_encoding: str = "cl100k_base"):
        self.max_tokens = max_tokens
        
        # Tiktoken для підрахунку (approximation для Llama)
        try:
            self.encoding = tiktoken.get_encoding(model_encoding)
        except:
            self.encoding = None
            logger.warning("Tiktoken not available, using approximation")
    
    def count_tokens(self, text: str) -> int:
        """Підрахувати кількість токенів"""
        if self.encoding:
            return len(self.encoding.encode(text))
        else:
            # Rough approximation: 1 token ≈ 4 chars for English, 2-3 for Ukrainian
            return len(text) // 3
    
    def truncate(
        self,
        messages: List[Dict],
        max_tokens: int = None
    ) -> List[Dict]:
        """
        Обрізати messages щоб помістились в context window
        Залишає system message, видаляє старі user/assistant messages
        """
        max_tokens = max_tokens or self.max_tokens
        
        # Підрахувати загальну кількість токенів
        total_tokens = sum(
            self.count_tokens(m.get("content", ""))
            for m in messages
        )
        
        if total_tokens <= max_tokens:
            return messages
        
        # Потрібно обрізати
        # Залишити system message, latest user/assistant
        system_messages = [m for m in messages if m["role"] == "system"]
        conversation = [m for m in messages if m["role"] != "system"]
        
        # Рахувати токени system
        system_tokens = sum(
            self.count_tokens(m["content"])
            for m in system_messages
        )
        
        available_tokens = max_tokens - system_tokens - 500  # reserve for response
        
        # Додавати з кінця (найновіші)
        truncated_conversation = []
        current_tokens = 0
        
        for message in reversed(conversation):
            msg_tokens = self.count_tokens(message["content"])
            
            if current_tokens + msg_tokens <= available_tokens:
                truncated_conversation.insert(0, message)
                current_tokens += msg_tokens
            else:
                break
        
        result = system_messages + truncated_conversation
        
        logger.info(
            f"Context truncated: {total_tokens} -> "
            f"{sum(self.count_tokens(m['content']) for m in result)} tokens"
        )
        
        return result
```

---

## 🎓 Fine-tuning (Опціонально)

### Чи потрібен Fine-tuning?

| Сценарій | Fine-tune? |
|----------|-----------|
| **Загальні питання** | ❌ Достатньо RAG |
| **Специфічна термінологія** | ⚠️ Можна LoRA |
| **Певний стиль відповідей** | ✅ Рекомендовано |
| **Висока точність** | ✅ Рекомендовано |

### LoRA Fine-tuning (якщо потрібно)

```python
# scripts/finetune_lora.py
"""
LoRA fine-tuning Llama 3.1 на українських даних університету
"""
from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training
from transformers import (
    AutoModelForCausalLM,
    AutoTokenizer,
    TrainingArguments,
    Trainer
)
from datasets import load_dataset
import torch


def main():
    # 1. Load model
    model_name = "meta-llama/Llama-3.1-8B-Instruct"
    
    tokenizer = AutoTokenizer.from_pretrained(model_name)
    model = AutoModelForCausalLM.from_pretrained(
        model_name,
        load_in_4bit=True,
        torch_dtype=torch.float16,
        device_map="auto"
    )
    
    # 2. LoRA config
    lora_config = LoraConfig(
        r=16,
        lora_alpha=32,
        target_modules=["q_proj", "k_proj", "v_proj", "o_proj"],
        lora_dropout=0.05,
        bias="none",
        task_type="CAUSAL_LM"
    )
    
    # 3. Prepare model
    model = prepare_model_for_kbit_training(model)
    model = get_peft_model(model, lora_config)
    
    # 4. Load dataset
    # Підготувати дані у форматі:
    # {"messages": [{"role": "user", "content": "..."}, {"role": "assistant", "content": "..."}]}
    dataset = load_dataset("json", data_files="./data/qa_pairs.jsonl", split="train")
    
    # 5. Training
    training_args = TrainingArguments(
        output_dir="./models/llama-ua-finetuned",
        num_train_epochs=3,
        per_device_train_batch_size=4,
        gradient_accumulation_steps=4,
        warmup_steps=100,
        learning_rate=2e-4,
        fp16=True,
        logging_steps=10,
        save_steps=500
    )
    
    trainer = Trainer(
        model=model,
        args=training_args,
        train_dataset=dataset,
        tokenizer=tokenizer
    )
    
    trainer.train()
    
    # 6. Merge LoRA weights
    merged_model = model.merge_and_unload()
    merged_model.save_pretrained("./models/llama-ua-final")
    
    # 7. Convert to GGUF (for Ollama)
    # git clone https://github.com/ggerganov/llama.cpp
    # cd llama.cpp && python convert.py ./models/llama-ua-final --outfile llama-ua.gguf
    # ./quantize llama-ua.gguf llama-ua-q5_K_M.gguf q5_K_M
    # Modelfile: FROM ./llama-ua-q5_K_M.gguf
    # ollama create ua-llama-finetuned -f Modelfile


if __name__ == "__main__":
    main()
```

### Dataset Format

```jsonl
# data/qa_pairs.jsonl
{"messages": [{"role": "system", "content": "Ти - консультант університету"}, {"role": "user", "content": "Які спеціальності є?"}, {"role": "assistant", "content": "В нашому університеті є 15 спеціальностей..."}]}
{"messages": [{"role": "system", "content": "..."}, {"role": "user", "content": "Як подати документи?"}, {"role": "assistant", "content": "Щоб подати документи, вам потрібно..."}]}
```

---

## ⚡ Performance Optimization

### 1. Model Preloading

```bash
# Ollama автоматично preload модель при першому запиті
# Але можна preload заздалегідь:
curl http://localhost:11434/api/generate -d '{
  "model": "llama3.1:8b-instruct-q5_K_M",
  "prompt": "test",
  "keep_alive": "10m"
}'
```

### 2. Quantization Trade-offs

| Quantization | Size | Quality Loss | Speed |
|--------------|------|--------------|-------|
| **F16** (full) | 16GB | None | 1x |
| **Q8_0** | 8GB | Minimal | ~1.1x |
| **Q5_K_M** | 5GB | Low | ~1.2x |
| **Q4_K_M** | 4.5GB | Moderate | ~1.3x |

**Рекомендація**: Q5_K_M (найкращий баланс)

### 3. Context Caching

```python
# Зберегти KV cache між запитами
import requests

# Keep model loaded
requests.post("http://localhost:11434/api/generate", json={
    "model": "llama3.1:8b-instruct-q5_K_M",
    "prompt": "warmup",
    "keep_alive": "30m"  # тримати 30 хвилин
})
```

### 4. Batch Processing

```python
# Якщо багато одночасних запитів
async def batch_generate(prompts: list):
    """Обробити пакет запитів паралельно"""
    tasks = [
        generate_single(prompt)
        for prompt in prompts
    ]
    return await asyncio.gather(*tasks)
```

### 5. GPU Monitoring

```python
# scripts/monitor_gpu.py
import subprocess
import time

def monitor_gpu():
    while True:
        result = subprocess.run(
            ['nvidia-smi', '--query-gpu=utilization.gpu,memory.used,memory.total,temperature.gpu', '--format=csv'],
            capture_output=True, text=True
        )
        print(result.stdout.strip())
        time.sleep(5)

if __name__ == "__main__":
    monitor_gpu()
```

---

## 🐳 Docker Setup

### Dockerfile

```dockerfile
# llm-service/Dockerfile
FROM ollama/ollama:latest

# Install Python
RUN apt-get update && apt-get install -y \
    python3.10 \
    python3-pip \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install Python packages
COPY requirements.txt .
RUN pip3 install --no-cache-dir -r requirements.txt

# Copy code
COPY . .

# Models directory
RUN mkdir -p /app/models

# Expose ports
EXPOSE 11434 8004

# Start script
COPY scripts/start.sh /start.sh
RUN chmod +x /start.sh

CMD ["/start.sh"]
```

### start.sh

```bash
#!/bin/bash
# Start Ollama in background
ollama serve &

# Wait for Ollama to be ready
sleep 5

# Pull models
echo "Pulling models..."
ollama pull llama3.1:8b-instruct-q5_K_M

# Create custom model
if [ -f "/app/models/Modelfile.llama3.1" ]; then
    ollama create ua-llama -f /app/models/Modelfile.llama3.1
fi

# Start FastAPI wrapper
python3 main.py
```

### docker-compose snippet

```yaml
llm-service:
  build: ./llm-service
  container_name: llm-service
  runtime: nvidia
  environment:
    - NVIDIA_VISIBLE_DEVICES=all
    - OLLAMA_NUM_PARALLEL=4
    - OLLAMA_MAX_LOADED_MODELS=2
  volumes:
    - ollama-data:/root/.ollama
    - ./llm-service/models:/app/models
  ports:
    - "11434:11434"
    - "8004:8004"
  networks:
    - agent-network
  deploy:
    resources:
      reservations:
        devices:
          - driver: nvidia
            count: 1
            capabilities: [gpu]
```

---

## 🧪 Тестування

### Test Prompts

```python
# scripts/test_prompts.py
import asyncio
import aiohttp


async def test_agent(agent_name: str, question: str):
    """Тест agent prompt"""
    async with aiohttp.ClientSession() as session:
        payload = {
            "messages": [
                {"role": "user", "content": question}
            ],
            "agent_name": agent_name
        }
        
        async with session.post(
            "http://localhost:8004/api/chat",
            json=payload
        ) as resp:
            data = await resp.json()
            
            print(f"\n=== {agent_name} ===")
            print(f"Q: {question}")
            print(f"A: {data['response']}")
            print(f"Tokens/s: {data['tokens_per_second']:.1f}")


async def main():
    tests = [
        ("orchestrator", "Які спеціальності є на факультеті інформатики?"),
        ("faq-agent", "Розкажіть про історію університету"),
        ("admission-agent", "Які прохідні бали на комп'ютерні науки?"),
        ("faculty-agent", "Хто є деканом факультету економіки?"),
        ("career-agent", "Куди працевлаштовуються випускники IT?"),
        ("documents-agent", "Які документи потрібні для вступу?")
    ]
    
    for agent_name, question in tests:
        await test_agent(agent_name, question)
        await asyncio.sleep(0.5)


if __name__ == "__main__":
    asyncio.run(main())
```

### Benchmark

```python
# scripts/benchmark.py
import asyncio
import aiohttp
import time


async def benchmark():
    """Benchmark LLM performance"""
    test_prompts = [
        "Привіт!",
        "Розкажи про комп'ютерні науки",
        "Які документи потрібні для вступу на програмування?",
        # ... more
    ] * 10  # 50 запитів
    
    async with aiohttp.ClientSession() as session:
        start = time.time()
        
        tasks = []
        for prompt in test_prompts:
            task = session.post(
                "http://localhost:8004/api/chat",
                json={"messages": [{"role": "user", "content": prompt}]}
            )
            tasks.append(task)
        
        responses = await asyncio.gather(*[asyncio.create_task(t) for t in tasks])
        
        # Cleanup
        for r in responses:
            r.close()
        
        elapsed = time.time() - start
    
    print(f"\nBenchmark Results:")
    print(f"Total requests: {len(test_prompts)}")
    print(f"Total time: {elapsed:.2f}s")
    print(f"Throughput: {len(test_prompts)/elapsed:.1f} req/s")


if __name__ == "__main__":
    asyncio.run(benchmark())
```

---

## 📊 Метрики

### Prometheus Metrics

```python
from prometheus_client import Counter, Histogram, Gauge

llm_requests = Counter(
    'llm_requests_total',
    'Total LLM requests',
    ['agent', 'model']
)

llm_latency = Histogram(
    'llm_request_duration_seconds',
    'LLM request duration'
)

llm_tokens_per_second = Histogram(
    'llm_tokens_per_second',
    'Generation speed in tokens per second'
)

llm_active_models = Gauge(
    'llm_active_models',
    'Number of models currently loaded'
)

# Usage
@llm_latency.time()
async def chat(request):
    response = await call_ollama(...)
    
    llm_tokens_per_second.observe(response.tokens_per_second)
    llm_requests.labels(
        agent=request.agent_name,
        model=response.model
    ).inc()
    
    return response
```

---

## 🔗 Інтеграція з Backend

```python
# backend/services/llm_service.py
import aiohttp
import json
from typing import List, Dict, Optional


class LLMServiceClient:
    def __init__(self, llm_url: str = "http://llm-service:8004"):
        self.llm_url = llm_url
    
    async def chat(
        self,
        messages: List[Dict],
        agent_name: str,
        model: Optional[str] = None,
        temperature: float = 0.7
    ) -> str:
        """
        Відправити chat запит до LLM service
        """
        async with aiohttp.ClientSession() as session:
            payload = {
                "messages": messages,
                "agent_name": agent_name,
                "temperature": temperature
            }
            if model:
                payload["model"] = model
            
            async with session.post(
                f"{self.llm_url}/api/chat",
                json=payload,
                timeout=aiohttp.ClientTimeout(total=30)
            ) as resp:
                data = await resp.json()
                return data["response"]
    
    async def stream_chat(
        self,
        messages: List[Dict],
        agent_name: str
    ):
        """
        Streaming chat
        """
        async with aiohttp.ClientSession() as session:
            async with session.post(
                f"{self.llm_url}/api/chat/stream",
                json={"messages": messages, "agent_name": agent_name}
            ) as resp:
                async for line in resp.content:
                    if line:
                        chunk = json.loads(line)
                        if chunk != "[DONE]":
                            yield chunk.get("content", "")
```

---

## 📋 TODO / Подальші Покращення

- [ ] Додати support для function calling (tools)
- [ ] Implement streaming responses
- [ ] Додати cache layer (Redis)
- [ ] Створити dashboard для моніторингу
- [ ] A/B testing різних моделей
- [ ] Додати guardrails (content filtering)
- [ ] Multi-model support (routing по складності)
- [ ] Fine-tune на реальних даних університету

---

**Версія**: 1.0  
**Статус**: ✅ Готово до реалізації
