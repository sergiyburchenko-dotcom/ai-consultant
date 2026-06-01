# Специфікація: A2A Протокол та Google ADK

## 📋 Зміст

1. [Огляд](#огляд)
2. [Архітектура агентів](#архітектура-агентів)
3. [A2A Протокол - Деталі](#a2a-протокол---деталі)
4. [Google ADK - Інтеграція](#google-adk---інтеграція)
5. [Реалізація Orchestrator Agent](#реалізація-orchestrator-agent)
6. [Реалізація Specialist Agents](#реалізація-specialist-agents)
7. [Agent Cards](#agent-cards)
8. [Message Flow](#message-flow)
9. [Communication Patterns](#communication-patterns)
10. [Код Приклади](#код-приклади)

---

## 🎯 Огляд

Multi-agent система побудована на:
- **Google ADK (Agent Development Kit)** - фреймворк для створення агентів
- **A2A Protocol (Agent-to-Agent)** v1.0 - стандарт комунікації між агентами
- **MCP (Model Context Protocol)** - для tool integration

### Ключові Принципи

| Принцип | Опис |
|---------|------|
| **Оpaque Execution** | Агенти не розкривають внутрішню логіку |
| **Capability Discovery** | Agent Cards описують можливості |
| **Async-First** | Підтримка long-running tasks |
| **Streaming** | Real-time відповіді через SSE |
| **Multi-Modal** | Text, files, structured data |

---

## 🏗️ Архітектура Агентів

### Структура Системи

```
┌─────────────────────────────────────────────────────────────────────────┐
│                      A2A GATEWAY (Port 8000)                            │
│                  FastAPI + Google ADK + a2a-sdk                         │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                ┌───────────────────┼───────────────────┐
                │                   │                   │
                ▼                   ▼                   ▼
        ┌───────────────┐   ┌───────────────┐   ┌───────────────┐
        │ Orchestrator  │   │ Orchestrator  │   │ Orchestrator  │
        │  (Instance 1) │   │  (Instance 2) │   │  (Instance N) │
        │   Port 8000   │   │   Port 8000   │   │   Port 8000   │
        └───────┬───────┘   └───────┬───────┘   └───────┬───────┘
                │                   │                   │
                │         A2A Protocol (HTTP/JSON-RPC)  │
                │                   │                   │
                └───────────────────┼───────────────────┘
                                    │
        ┌───────────┬───────────────┼───────────────┬───────────┐
        │           │               │               │           │
        ▼           ▼               ▼               ▼           ▼
    ┌───────┐  ┌───────┐       ┌───────┐       ┌───────┐   ┌───────┐
    │ FAQ   │  │Admiss.│       │Faculty│       │Career │   │ Docs  │
    │ Agent │  │ Agent │       │ Agent │       │ Agent │   │ Agent │
    │ :8101 │  │ :8102 │       │ :8103 │       │ :8104 │   │ :8105 │
    └───────┘  └───────┘       └───────┘       └───────┘   └───────┘
```

### Список Агентів

| Agent | Port | Specialty | Tools | Model |
|-------|------|-----------|-------|-------|
| **Orchestrator** | 8000 | Routing, intent classification | Memory, all specialists | Llama 3.1 8B |
| **FAQ Agent** | 8101 | Загальні питання | Vector search, FAQ DB | Llama 3.1 8B |
| **Admission Agent** | 8102 | Вимоги до вступу | Vector search, rules DB | Llama 3.1 8B |
| **Faculty Agent** | 8103 | Факультети, кафедри | Vector search, faculty DB | Llama 3.1 8B |
| **Career Agent** | 8104 | Кар'єрні перспективи | Vector search, alumni DB | Llama 3.1 8B |
| **Documents Agent** | 8105 | Документи, заяви | Vector search, templates DB | Llama 3.1 8B |

---

## 🔄 A2A Протокол - Деталі

### Основні Концепції

#### 1. Agent Card

Кожен агент публікує metadata через `/.well-known/agent-card.json`:

```python
agent_card = AgentCard(
    name="university-faq-agent",
    description="Агент для відповідей на загальні питання про університет",
    url="http://faq-agent:8101/a2a/jsonrpc",
    version="1.0.0",
    protocolVersion="1.0.0",
    capabilities={
        "streaming": True,
        "pushNotifications": False,
        "extensions": []
    },
    skills=[
        {
            "id": "general-info",
            "name": "Загальна інформація",
            "description": "Питання про університет, історію, місію"
        },
        {
            "id": "contacts",
            "name": "Контакти",
            "description": "Контактна інформація, адреси, телефони"
        }
    ],
    defaultInputModes=["text", "audio"],
    defaultOutputModes=["text"],
    authentication={
        "schemes": ["api-key"]
    }
)
```

#### 2. Message Format

```python
message = Message(
    messageId="uuid-v4",
    role="user",  # або "agent"
    parts=[
        Part(kind="text", text="Які факультети є в університеті?")
    ],
    metadata={
        "session_id": "sess-123",
        "user_id": "user-456",
        "language": "uk"
    }
)
```

#### 3. Task Lifecycle

```
┌─────────┐     ┌─────────┐     ┌──────────┐
│submitted│────►│ working │────►│completed │
└─────────┘     └────┬────┘     └──────────┘
                      │
                      ├──► failed
                      ├──► canceled
                      └──► rejected
```

#### 4. Core Operations

| Operation | Type | Опис |
|-----------|------|------|
| `SendMessage` | Request/Response | Основна операція, повертає Task або Message |
| `SendStreamingMessage` | Server-Sent Events | Real-time streaming відповіді |
| `GetTask` | Request/Response | Отримати стан task |
| `CancelTask` | Request/Response | Скасувати task |
| `ListTasks` | Request/Response | Список tasks з фільтрами |

---

## 🤖 Google ADK - Інтеграція

### Структура Agent Project

```
backend/
├── agents/
│   ├── __init__.py
│   ├── base_agent.py           # Базовий клас для всіх агентів
│   ├── orchestrator.py         # Orchestrator agent
│   └── specialists/
│       ├── __init__.py
│       ├── faq_agent.py
│       ├── admission_agent.py
│       ├── faculty_agent.py
│       ├── career_agent.py
│       └── documents_agent.py
├── a2a/
│   ├── __init__.py
│   ├── server.py                # A2A server setup
│   ├── client.py                # A2A client
│   └── agent_cards/             # Agent card configs
│       ├── orchestrator.json
│       ├── faq_agent.json
│       └── ...
└── tools/                       # Tools available to agents
    ├── __init__.py
    ├── knowledge_search.py
    ├── memory_store.py
    └── ...
```

### Base Agent Implementation

```python
# agents/base_agent.py
from google.adk import Agent, AgentConfig
from google.adk.tools import MCPTool
from a2a_sdk import A2AServer, AgentCard, AgentExecutor
from a2a_sdk.server.handlers import DefaultRequestHandler
from a2a_sdk.server.transport import A2AHTTPHandler
from typing import Dict, Any, List
import logging
import os

logger = logging.getLogger(__name__)


class BaseUniversityAgent(Agent):
    """
    Базовий клас для всіх агентів університету
    """
    
    def __init__(
        self,
        name: str,
        description: str,
        system_prompt: str,
        port: int,
        skills: List[Dict[str, str]],
        tools: List[Any] = None,
        model: str = "llama3.1:8b"
    ):
        # Agent configuration
        config = AgentConfig(
            name=name,
            description=description,
            model=model,
            temperature=0.7,
            max_tokens=2048,
            system_prompt=system_prompt
        )
        
        super().__init__(config=config)
        
        self.name = name
        self.description = description
        self.port = port
        self.skills = skills
        self.tools = tools or []
        
        # A2A setup
        self.agent_card = self._build_agent_card()
        self.executor = self._build_executor()
        self.server = None
    
    def _build_agent_card(self) -> AgentCard:
        """Створити Agent Card для реєстрації"""
        return AgentCard(
            name=self.name,
            description=self.description,
            url=f"http://{self.name}:{self.port}/a2a/jsonrpc",
            version="1.0.0",
            protocolVersion="1.0.0",
            capabilities={
                "streaming": True,
                "pushNotifications": False,
                "extensions": []
            },
            skills=self.skills,
            defaultInputModes=["text", "audio"],
            defaultOutputModes=["text"],
            authentication={
                "schemes": ["api-key"]
            }
        )
    
    def _build_executor(self) -> AgentExecutor:
        """Створити executor з custom logic"""
        raise NotImplementedError
    
    async def start(self):
        """Запустити A2A server"""
        handler = DefaultRequestHandler(
            executor=self.executor,
            agent_card=self.agent_card
        )
        self.server = A2AHTTPHandler(handler, port=self.port)
        await self.server.start()
        logger.info(f"Agent {self.name} started on port {self.port}")
    
    async def stop(self):
        """Зупинити A2A server"""
        if self.server:
            await self.server.stop()
            logger.info(f"Agent {self.name} stopped")
    
    async def health_check(self) -> Dict[str, Any]:
        """Health check endpoint"""
        return {
            "status": "healthy",
            "agent": self.name,
            "version": self.agent_card.version
        }
```

---

## 🎯 Реалізація Orchestrator Agent

```python
# agents/orchestrator.py
from .base_agent import BaseUniversityAgent
from a2a_sdk import AgentExecutor, Message, Part, Task
from google.adk.tools import RemoteAgentTool
from typing import Dict, List, Any
import logging
import json

logger = logging.getLogger(__name__)


class OrchestratorAgent(BaseUniversityAgent):
    """
    Головний агент-оркестратор.
    Маршрутизує питання абітурієнтів до відповідних спеціалістів.
    """
    
    def __init__(self):
        system_prompt = """
Ти - головний консультант приймальної комісії університету.

Твоя роль:
1. Визначити намір (intent) питання абітурієнта
2. Викликати відповідного спеціалізованого агента
3. Синтезувати відповідь у дружній формі
4. Підтримувати контекст розмови

Доступні спеціалісти:
- faq-agent: Загальні питання про університет
- admission-agent: Вимоги до вступу, спеціальності
- faculty-agent: Інформація про факультети
- career-agent: Кар'єрні перспективи випускників
- documents-agent: Документи для вступу

Правила:
- Відповідай ТІЛЬКИ українською мовою
- Будь ввічливим та професійним
- Якщо не знаєш - визнай це
- Завжди надавай корисну інформацію
"""
        
        # Визначити tools для виклику інших агентів
        tools = [
            RemoteAgentTool(
                name="faq-agent",
                url="http://faq-agent:8101/a2a/jsonrpc",
                description="Загальні питання про університет"
            ),
            RemoteAgentTool(
                name="admission-agent",
                url="http://admission-agent:8102/a2a/jsonrpc",
                description="Вимоги до вступу та спеціальності"
            ),
            RemoteAgentTool(
                name="faculty-agent",
                url="http://faculty-agent:8103/a2a/jsonrpc",
                description="Інформація про факультети"
            ),
            RemoteAgentTool(
                name="career-agent",
                url="http://career-agent:8104/a2a/jsonrpc",
                description="Кар'єрні перспективи"
            ),
            RemoteAgentTool(
                name="documents-agent",
                url="http://documents-agent:8105/a2a/jsonrpc",
                description="Документи для вступу"
            )
        ]
        
        super().__init__(
            name="orchestrator-agent",
            description="Головний консультант, маршрутизує питання до спеціалістів",
            system_prompt=system_prompt,
            port=8000,
            skills=[
                {
                    "id": "intent-classification",
                    "name": "Класифікація намірів",
                    "description": "Визначення категорії питання"
                },
                {
                    "id": "agent-routing",
                    "name": "Маршрутизація агентів",
                    "description": "Виклик відповідного спеціаліста"
                }
            ],
            tools=tools
        )
        
        # Routing rules
        self.routing_rules = {
            "faq": ["що таке", "розкажи", "як працює", "історія", "місія"],
            "admission": ["вступ", "спеціальність", "бал", "іспит", "зарахування"],
            "faculty": ["факультет", "кафедра", "деканат", "декан", "викладач"],
            "career": ["кар'єра", "працевлаштування", "зарплата", "випускники"],
            "documents": ["документи", "заява", "довідка", "копія", "оригінал"]
        }
    
    def _build_executor(self) -> AgentExecutor:
        return OrchestratorExecutor(self)


class OrchestratorExecutor(AgentExecutor):
    """Executor для orchestrator agent"""
    
    def __init__(self, agent: OrchestratorAgent):
        self.agent = agent
    
    async def execute(self, context) -> Dict[str, Any]:
        """
        Обробити вхідне повідомлення
        """
        user_message = context.message.parts[0].text
        session_id = context.message.metadata.get("session_id")
        
        logger.info(f"[Orchestrator] Received: {user_message}")
        
        # Крок 1: Визначити намір (intent)
        intent = await self._classify_intent(user_message)
        logger.info(f"[Orchestrator] Intent: {intent}")
        
        # Крок 2: Викликати відповідного агента через A2A
        specialist_response = await self._call_specialist(
            intent=intent,
            message=user_message,
            session_id=session_id
        )
        
        # Крок 3: Синтезувати фінальну відповідь
        final_response = await self._synthesize_response(
            user_message=user_message,
            specialist_response=specialist_response,
            intent=intent
        )
        
        return {
            "message": {
                "role": "agent",
                "parts": [{"kind": "text", "text": final_response}]
            },
            "metadata": {
                "intent": intent,
                "specialist_called": intent
            }
        }
    
    async def _classify_intent(self, message: str) -> str:
        """
        Класифікувати намір питання
        """
        message_lower = message.lower()
        
        # Rule-based classification (швидко)
        for intent, keywords in self.agent.routing_rules.items():
            if any(keyword in message_lower for keyword in keywords):
                return intent
        
        # Fallback: використати LLM для класифікації
        classification_prompt = f"""
        Визнач категорію питання абітурієнта. Поверни ТІЛЬКИ одне слово:
        - faq - загальні питання
        - admission - вступ/спеціальності
        - faculty - факультети
        - career - кар'єра
        - documents - документи
        
        Питання: {message}
        """
        
        response = await self.agent.generate(classification_prompt)
        return response.strip().lower()
    
    async def _call_specialist(
        self,
        intent: str,
        message: str,
        session_id: str
    ) -> str:
        """
        Викликати specialist agent через A2A
        """
        tool = next(
            (t for t in self.agent.tools if t.name == f"{intent}-agent"),
            None
        )
        
        if not tool:
            return "Вибачте, я не можу знайти відповідного спеціаліста."
        
        # A2A виклик
        a2a_message = Message(
            messageId="uuid",
            role="user",
            parts=[Part(kind="text", text=message)],
            metadata={
                "session_id": session_id,
                "language": "uk"
            }
        )
        
        result = await tool.send_message(a2a_message)
        return result.parts[0].text
    
    async def _synthesize_response(
        self,
        user_message: str,
        specialist_response: str,
        intent: str
    ) -> str:
        """
        Синтезувати фінальну відповідь
        """
        synthesis_prompt = f"""
        Ти - дружній консультант університету. 
        Абітурієнт запитав: "{user_message}"
        
        Спеціаліст ({intent}) відповів: "{specialist_response}"
        
        Сформуй остаточну відповідь для абітурієнта:
        - Українською мовою
        - Дружньо та професійно
        - Коротко та по суті
        - Додай наступний крок (що ще запитати, куди звернутись)
        """
        
        return await self.agent.generate(synthesis_prompt)
```

---

## 🔧 Реалізація Specialist Agents

### FAQ Agent

```python
# agents/specialists/faq_agent.py
from ..base_agent import BaseUniversityAgent
from a2a_sdk import AgentExecutor, Message, Part
from google.adk.tools import MCPTool
import logging

logger = logging.getLogger(__name__)


class FAQAgent(BaseUniversityAgent):
    """
    Агент для загальних питань про університет
    """
    
    def __init__(self):
        system_prompt = """
Ти - експерт з загальної інформації про університет.

Твоя сфера:
- Історія університету
- Місія та цінності
- Загальна структура
- Контактна інформація
- Загальні правила та політики

Завжди:
- Відповідай українською
- Використовуй тільки перевірену інформацію з бази знань
- Якщо не знаєш - визнай чесно
- Будь конкретним та корисним
"""
        
        tools = [
            MCPTool(
                name="knowledge-search",
                description="Пошук в базі знань FAQ",
                server_url="http://vector-db:8006/mcp"
            )
        ]
        
        super().__init__(
            name="faq-agent",
            description="Загальні питання про університет",
            system_prompt=system_prompt,
            port=8101,
            skills=[
                {"id": "general-info", "name": "Загальна інформація"},
                {"id": "history", "name": "Історія університету"},
                {"id": "contacts", "name": "Контакти"}
            ],
            tools=tools
        )
    
    def _build_executor(self) -> AgentExecutor:
        return FAQExecutor(self)


class FAQExecutor(AgentExecutor):
    def __init__(self, agent: FAQAgent):
        self.agent = agent
    
    async def execute(self, context) -> dict:
        user_message = context.message.parts[0].text
        logger.info(f"[FAQ Agent] Query: {user_message}")
        
        # Пошук в knowledge base
        search_tool = self.agent.tools[0]
        docs = await search_tool.search(
            query=user_message,
            collection="faq",
            top_k=3
        )
        
        # Генерація відповіді
        context_text = "\n\n".join([d.content for d in docs])
        
        response_prompt = f"""
Контекст з бази знань:
{context_text}

Питання користувача: {user_message}

Дай відповідь українською мовою, використовуючи тільки наданий контекст.
"""
        
        response = await self.agent.generate(response_prompt)
        
        return {
            "message": {
                "role": "agent",
                "parts": [{"kind": "text", "text": response}]
            },
            "metadata": {
                "source": "faq",
                "docs_used": len(docs)
            }
        }
```

### Admission Agent

```python
# agents/specialists/admission_agent.py
from ..base_agent import BaseUniversityAgent
from a2a_sdk import AgentExecutor
from google.adk.tools import MCPTool
import logging

logger = logging.getLogger(__name__)


class AdmissionAgent(BaseUniversityAgent):
    """
    Агент з питань вступу та спеціальностей
    """
    
    def __init__(self):
        system_prompt = """
Ти - експерт з питань вступу до університету.

Твоя сфера:
- Спеціальності та напрямки
- Прохідні бали (минулі роки)
- Вимоги до абітурієнтів
- Конкурсні предмети
- Дедлайни подачі документів
- Пільги та квоти

Завжди:
- Відповідай українською
- Надавай актуальну інформацію
- Якщо інформація може змінитись - попереджай
- Будь точним з цифрами
"""
        
        tools = [
            MCPTool(
                name="knowledge-search",
                description="Пошук правил вступу",
                server_url="http://vector-db:8006/mcp"
            ),
            MCPTool(
                name="structured-query",
                description="Запити до structured DB (PostgreSQL)",
                server_url="http://postgres:5432/mcp"
            )
        ]
        
        super().__init__(
            name="admission-agent",
            description="Вимоги до вступу, спеціальності",
            system_prompt=system_prompt,
            port=8102,
            skills=[
                {"id": "requirements", "name": "Вимоги до вступу"},
                {"id": "specialties", "name": "Спеціальності"},
                {"id": "deadlines", "name": "Дедлайни"},
                {"id": "scores", "name": "Прохідні бали"}
            ],
            tools=tools
        )
    
    def _build_executor(self) -> AgentExecutor:
        return AdmissionExecutor(self)


class AdmissionExecutor(AgentExecutor):
    def __init__(self, agent: AdmissionAgent):
        self.agent = agent
    
    async def execute(self, context) -> dict:
        user_message = context.message.parts[0].text
        logger.info(f"[Admission Agent] Query: {user_message}")
        
        # Hybrid search: structured + vector
        # Спочатку перевіряємо чи є питання про конкретні дані
        
        # Vector search для загальної інформації
        search_tool = self.agent.tools[0]
        docs = await search_tool.search(
            query=user_message,
            collection="admission_rules",
            top_k=3
        )
        
        context_text = "\n\n".join([d.content for d in docs])
        
        response_prompt = f"""
Контекст про вступ:
{context_text}

Питання абітурієнта: {user_message}

Дай чітку відповідь українською мовою.
"""
        
        response = await self.agent.generate(response_prompt)
        
        return {
            "message": {
                "role": "agent",
                "parts": [{"kind": "text", "text": response}]
            }
        }
```

---

## 📋 Agent Cards

### Orchestrator Card

```json
{
  "name": "university-orchestrator",
  "description": "Головний консультант приймальної комісії",
  "url": "http://orchestrator:8000/a2a/jsonrpc",
  "version": "1.0.0",
  "protocolVersion": "1.0.0",
  "capabilities": {
    "streaming": true,
    "pushNotifications": false,
    "extensions": []
  },
  "skills": [
    {
      "id": "intent-classification",
      "name": "Intent Classification"
    },
    {
      "id": "agent-routing",
      "name": "Agent Routing"
    }
  ],
  "defaultInputModes": ["text", "audio"],
  "defaultOutputModes": ["text"]
}
```

### FAQ Agent Card

```json
{
  "name": "university-faq",
  "description": "Загальні питання про університет",
  "url": "http://faq-agent:8101/a2a/jsonrpc",
  "version": "1.0.0",
  "protocolVersion": "1.0.0",
  "capabilities": {
    "streaming": true,
    "pushNotifications": false
  },
  "skills": [
    {
      "id": "general-info",
      "name": "Загальна інформація"
    },
    {
      "id": "history",
      "name": "Історія"
    },
    {
      "id": "contacts",
      "name": "Контакти"
    }
  ]
}
```

---

## 🔄 Message Flow

### Приклад: Питання про спеціальності

```
┌─────────┐         ┌──────────────┐         ┌──────────────┐
│ Client  │         │ Orchestrator │         │ Admission    │
│         │         │ Agent        │         │ Agent        │
└────┬────┘         └──────┬───────┘         └──────┬───────┘
     │                     │                        │
     │  1. A2A: SendMessage                       │
     │  "Які спеціальності?"                       │
     │────────────────────►│                        │
     │                     │                        │
     │                     │  2. Intent: admission  │
     │                     │  ───────────┐          │
     │                     │            │          │
     │                     │  3. A2A: SendMessage   │
     │                     │  "Які спеціальності?"  │
     │                     │───────────────────────►│
     │                     │                        │
     │                     │                        │ 4. Search KB
     │                     │                        │ ──────────►
     │                     │                        │
     │                     │                        │ 5. Generate
     │                     │                        │    Response
     │                     │                        │ ──────────►
     │                     │                        │
     │                     │  6. A2A: Response      │
     │                     │  "Є 15 спеціальностей.."│
     │                     │◄───────────────────────│
     │                     │                        │
     │                     │  7. Synthesize         │
     │                     │  ───────────┐          │
     │                     │            │          │
     │                     │            │          │
     │  8. A2A: Response   │            │          │
     │  "Наші основні..."  │            │          │
     │◄────────────────────│            │          │
     │                     │            │          │
```

---

## 💬 Communication Patterns

### 1. Simple Request/Response

```python
# Client -> Orchestrator
response = await client.send_message(
    message="Які факультети є?",
    agent_url="http://orchestrator:8000/a2a/jsonrpc"
)
print(response.parts[0].text)
```

### 2. Streaming Response

```python
# Client -> Orchestrator (streaming)
async for chunk in client.send_streaming_message(
    message="Розкажи про комп'ютерні науки",
    agent_url="http://orchestrator:8000/a2a/jsonrpc"
):
    if chunk.type == "text":
        print(chunk.text, end="", flush=True)
```

### 3. Multi-Agent Collaboration

```python
# Orchestrator викликає 2+ агентів паралельно
results = await asyncio.gather(
    call_agent("faculty-agent", "Розкажи про факультет інформатики"),
    call_agent("admission-agent", "Які спеціальності на факультеті інформатики?")
)

combined = synthesize([results[0], results[1]])
```

### 4. Long-Running Task

```python
# Для складних запитів
task = await client.send_message(
    message="Порівняй всі спеціальності з програмування",
    agent_url="http://orchestrator:8000/a2a/jsonrpc"
)

# Перевіряємо статус
while task.status.state in ["submitted", "working"]:
    await asyncio.sleep(1)
    task = await client.get_task(task.id)

# Отримуємо результат
print(task.artifacts[0].parts[0].text)
```

---

## 🔐 Security & Authentication

### API Key Authentication

```python
# Backend config
API_KEY = os.getenv("AGENT_API_KEY", "secret-key-123")

# A2A client з auth
client = A2AClient(
    agent_url="http://faq-agent:8101/a2a/jsonrpc",
    headers={"Authorization": f"Bearer {API_KEY}"}
)
```

### Service-to-Service Auth

```yaml
# docker-compose.yml
services:
  orchestrator:
    environment:
      - AGENT_API_KEY=${AGENT_API_KEY}
      - FAQ_AGENT_URL=http://faq-agent:8101
      - ADMISSION_AGENT_URL=http://admission-agent:8102
```

---

## 📊 Monitoring & Logging

### Structured Logging

```python
import structlog

logger = structlog.get_logger()

async def execute(self, context):
    log = logger.bind(
        agent=self.agent.name,
        session_id=context.message.metadata.get("session_id"),
        message_id=context.message.messageId
    )
    
    log.info("agent.execute.start")
    
    # ... logic ...
    
    log.info("agent.execute.complete", 
             duration_ms=duration,
             tokens_used=usage.total_tokens)
```

### Metrics (Prometheus)

```python
from prometheus_client import Counter, Histogram

agent_requests = Counter(
    'agent_requests_total',
    'Total agent requests',
    ['agent_name', 'intent']
)

agent_latency = Histogram(
    'agent_latency_seconds',
    'Agent response latency',
    ['agent_name']
)

@agent_latency.time()
async def execute(self, context):
    intent = await self._classify_intent(context.message.parts[0].text)
    agent_requests.labels(
        agent_name=self.agent.name,
        intent=intent
    ).inc()
    # ... rest of logic
```

---

## 🧪 Testing

### Unit Test Example

```python
# tests/test_orchestrator.py
import pytest
from agents.orchestrator import OrchestratorAgent

@pytest.mark.asyncio
async def test_intent_classification_admission():
    agent = OrchestratorAgent()
    
    intent = await agent.executor._classify_intent(
        "Які документи потрібні для вступу?"
    )
    
    assert intent in ["admission", "documents"]

@pytest.mark.asyncio
async def test_intent_classification_faculty():
    agent = OrchestratorAgent()
    
    intent = await agent.executor._classify_intent(
        "Розкажіть про факультет інформатики"
    )
    
    assert intent == "faculty"
```

### Integration Test

```python
# tests/integration/test_a2a_flow.py
import pytest
from a2a_sdk import A2AClient

@pytest.mark.asyncio
async def test_full_orchestrator_flow():
    """Тест повного flow: Client -> Orchestrator -> Specialist"""
    client = A2AClient("http://localhost:8000/a2a/jsonrpc")
    
    response = await client.send_message(
        message="Які спеціальності є на факультеті інформатики?",
        session_id="test-session-1"
    )
    
    assert response.metadata["intent"] == "admission"
    assert len(response.parts[0].text) > 0
    assert "спеціальност" in response.parts[0].text.lower()
```

---

## 📦 Deployment

### Docker Configuration

```dockerfile
# backend/Dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy code
COPY . .

# Environment
ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/app

# Run
CMD ["python", "-m", "agents.orchestrator"]
```

### Docker Compose

```yaml
# docker-compose.yml (snippet)
services:
  orchestrator:
    build: ./backend
    command: python -m agents.orchestrator
    ports:
      - "8000:8000"
    environment:
      - OLLAMA_URL=http://ollama:11434
      - VECTOR_DB_URL=http://chromadb:8000
      - FAQ_AGENT_URL=http://faq-agent:8101
      - ADMISSION_AGENT_URL=http://admission-agent:8102
    depends_on:
      - ollama
      - chromadb
      - faq-agent
      - admission-agent
    networks:
      - agent-network

  faq-agent:
    build:
      context: ./agents-service
      dockerfile: Dockerfile.agent
      args:
        AGENT_NAME: faq
    command: python -m uvicorn agents.faq.main:app --host 0.0.0.0 --port 8101
    expose:
      - "8101"
    environment:
      - LLM_BASE_URL=http://llm-service:8004
      - CHROMA_HOST=chromadb
    depends_on:
      - llm-service
      - chromadb
    networks:
      - agent-network

  # ... other agents
```

---

## 📈 Performance Optimization

### 1. Agent Response Caching

```python
from functools import lru_cache
import hashlib

class CachedAgent(BaseUniversityAgent):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.cache = {}
    
    def _get_cache_key(self, message: str, session_id: str) -> str:
        return hashlib.md5(
            f"{session_id}:{message}".encode()
        ).hexdigest()
    
    async def execute(self, context):
        cache_key = self._get_cache_key(
            context.message.parts[0].text,
            context.message.metadata.get("session_id", "")
        )
        
        if cache_key in self.cache:
            return self.cache[cache_key]
        
        result = await self._process(context)
        self.cache[cache_key] = result
        return result
```

### 2. Parallel Agent Calls

```python
import asyncio

async def get_complete_info(query: str):
    """Паралельний виклик кількох агентів"""
    tasks = [
        call_agent("admission-agent", query),
        call_agent("faculty-agent", query),
        call_agent("career-agent", query)
    ]
    
    results = await asyncio.gather(*tasks, return_exceptions=True)
    
    valid_results = [r for r in results if not isinstance(r, Exception)]
    return synthesize(valid_results)
```

### 3. Connection Pooling

```python
import aiohttp

class A2AClientPool:
    def __init__(self):
        self.session = None
    
    async def __aenter__(self):
        self.session = aiohttp.ClientSession(
            connector=aiohttp.TCPConnector(limit=100),
            timeout=aiohttp.ClientTimeout(total=30)
        )
        return self
    
    async def __aexit__(self, *args):
        await self.session.close()
```

---

## 🔗 Наступні Кроки

Після реалізації A2A переходимо до:
- [03-avatar-service.md](./03-avatar-service.md) - LivePortrait integration
- [04-llm-service.md](./04-llm-service.md) - Ollama + Llama 3.1 setup
- [06-backend-api.md](./06-backend-api.md) - FastAPI endpoints

---

**Версія**: 1.0  
**Статус**: ✅ Готово до реалізації
