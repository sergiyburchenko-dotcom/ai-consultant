# Специфікація: Backend API (FastAPI)

## 📋 Зміст

1. [Огляд](#огляд)
2. [Архітектура](#архітектура)
3. [API Endpoints](#api-endpoints)
4. [Session Management](#session-management)
5. [Chat Service](#chat-service)
6. [Voice Pipeline Integration](#voice-pipeline-integration)
7. [WebSocket Real-time](#websocket-real-time)
8. [Memory та Context](#memory-та-context)
9. [Error Handling](#error-handling)
10. [Authentication](#authentication)
11. [Код реалізації](#код-реалізації)

---

## 🎯 Огляд

**Backend API** - центральний orchestrator, що координує роботу всіх сервісів:
- Приймає запити від frontend
- Маршрутизує до A2A агентів
- Управляє сесіями
- Координує voice pipeline
- Обробляє real-time WebSocket з'єднання

### Технології

| Component | Технологія | Версія |
|-----------|-----------|--------|
| **Framework** | FastAPI | 0.110+ |
| **Server** | Uvicorn (ASGI) | 0.27+ |
| **WebSocket** | FastAPI WebSocket | Native |
| **A2A Client** | a2a-sdk | 1.0+ |
| **Agent Framework** | Google ADK | Latest |
| **Cache** | Redis | 7+ |
| **Session Store** | Redis | 7+ |
| **Rate Limiting** | slowapi | 0.1+ |

### Структура проекту

```
backend/
├── Dockerfile
├── requirements.txt
├── main.py                       # FastAPI app entry
├── config.py                     # Settings
├── api/
│   ├── __init__.py
│   ├── chat.py                   # /api/chat endpoints
│   ├── voice.py                  # /api/voice endpoints
│   ├── sessions.py               # /api/sessions endpoints
│   ├── websocket.py              # WS endpoints
│   └── health.py                 # /health
├── agents/
│   ├── __init__.py
│   ├── base_agent.py
│   ├── orchestrator.py
│   └── specialists/
│       ├── faq_agent.py
│       ├── admission_agent.py
│       ├── faculty_agent.py
│       ├── career_agent.py
│       └── documents_agent.py
├── a2a/
│   ├── __init__.py
│   ├── server.py
│   ├── client.py
│   └── agent_cards/
├── services/
│   ├── __init__.py
│   ├── chat_service.py
│   ├── voice_service.py
│   ├── avatar_service.py
│   ├── llm_service.py
│   ├── stt_service.py
│   └── tts_service.py
├── memory/
│   ├── __init__.py
│   ├── session_store.py
│   ├── conversation_history.py
│   └── user_preferences.py
├── models/
│   ├── __init__.py
│   ├── requests.py
│   └── responses.py
├── middleware/
│   ├── __init__.py
│   ├── auth.py
│   ├── rate_limit.py
│   └── logging.py
├── utils/
│   ├── __init__.py
│   ├── logger.py
│   └── exceptions.py
├── knowledge/
│   ├── data/
│   ├── ingestion.py
│   └── retriever.py
└── tests/
    ├── test_api.py
    ├── test_agents.py
    └── integration/
```

---

## 🏗️ Архітектура

### Request Flow

```
┌──────────────────────────────────────────────────────────────────────────┐
│                         REQUEST FLOW                                       │
├──────────────────────────────────────────────────────────────────────────┤
│                                                                           │
│  Client                                                                   │
│    │                                                                      │
│    │  POST /api/chat { message: "..." }                                   │
│    ▼                                                                      │
│  ┌─────────────────┐                                                     │
│  │  Middleware     │  JWT auth, rate limit, logging                      │
│  │  Layer          │                                                     │
│  └────────┬────────┘                                                     │
│           │                                                                │
│           ▼                                                                │
│  ┌─────────────────┐                                                     │
│  │  Chat Service   │  Validate, get/create session                       │
│  └────────┬────────┘                                                     │
│           │                                                                │
│           │  Route through A2A                                             │
│           ▼                                                                │
│  ┌─────────────────┐                                                     │
│  │  Orchestrator   │  Intent classification                              │
│  │  Agent          │  Agent routing                                      │
│  └────────┬────────┘                                                     │
│           │                                                                │
│           │  A2A SendMessage                                               │
│           ▼                                                                │
│  ┌─────────────────┐                                                     │
│  │  Specialist     │  Knowledge search                                   │
│  │  Agent          │  LLM generation                                     │
│  └────────┬────────┘                                                     │
│           │                                                                │
│           │  Response                                                      │
│           ▼                                                                │
│  ┌─────────────────┐                                                     │
│  │  Synthesize     │  Combine responses, add context                      │
│  │  Final Response │  Format output                                      │
│  └────────┬────────┘                                                     │
│           │                                                                │
│           │  { response: "...", metadata: {...} }                          │
│           ▼                                                                │
│  Client                                                                   │
│                                                                           │
└──────────────────────────────────────────────────────────────────────────┘
```

---

## 🔌 API Endpoints

### REST API

#### Health & Info

```http
GET /health
Response 200:
{
  "status": "healthy",
  "services": {
    "llm": "healthy",
    "stt": "healthy",
    "tts": "healthy",
    "avatar": "healthy",
    "chromadb": "healthy"
  },
  "version": "1.0.0"
}

GET /
Response 200:
{
  "service": "AI Avatar Consultant API",
  "version": "1.0.0",
  "agents": [...],
  "endpoints": [...]
}
```

#### Chat Endpoints

```http
POST /api/chat
Content-Type: application/json

Request:
{
  "message": "Які спеціальності є на факультеті інформатики?",
  "sessionId": "uuid",  // optional, створюється новий якщо відсутній
  "userId": "user-123",  // optional
  "stream": false
}

Response 200:
{
  "sessionId": "uuid",
  "response": "На факультеті інформатики є такі спеціальності...",
  "metadata": {
    "intent": "faculty",
    "agentCalled": "faculty-agent",
    "durationMs": 1234,
    "tokensUsed": 156
  },
  "timestamp": "2026-06-01T12:34:56Z"
}
```

```http
POST /api/chat/stream
Content-Type: application/json

Request:
{
  "message": "Розкажи детальніше про комп'ютерні науки",
  "sessionId": "uuid"
}

Response: Server-Sent Events
data: {"type": "start", "sessionId": "uuid"}

data: {"type": "chunk", "content": "Комп'ютерні"}

data: {"type": "chunk", "content": " науки - це"}

data: {"type": "chunk", "content": " спеціальність..."}

data: {"type": "end", "metadata": {...}}
```

#### Voice Endpoints

```http
POST /api/voice/transcribe
Content-Type: multipart/form-data

Request:
- audio: <WAV/MP3 file>

Response 200:
{
  "text": "Які документи потрібні для вступу?",
  "language": "uk",
  "confidence": 0.95,
  "duration": 3.2
}

POST /api/voice/synthesize
Content-Type: application/json

Request:
{
  "text": "Привіт! Як я можу допомогти?",
  "speaker": "mykyta"
}

Response 200: 
Content-Type: audio/wav
Body: <WAV audio bytes>
Headers:
  X-Duration: 2.5
  X-Processing-Time: 0.15

POST /api/voice/conversation
Content-Type: multipart/form-data

Request:
- audio: <WAV file>
- sessionId: "uuid"
- stream: false

Response 200:
{
  "userText": "Які спеціальності є?",
  "response": "Є 15 спеціальностей...",
  "audio": "<base64 encoded WAV>",  // або URL
  "metadata": {...}
}
```

#### Session Endpoints

```http
POST /api/sessions
Content-Type: application/json

Request:
{
  "userId": "user-123",
  "metadata": {}
}

Response 201:
{
  "sessionId": "uuid",
  "createdAt": "2026-06-01T12:34:56Z",
  "websocketUrl": "ws://backend:8000/ws/sessions/uuid"
}

GET /api/sessions/{sessionId}
Response 200:
{
  "sessionId": "uuid",
  "userId": "user-123",
  "createdAt": "2026-06-01T12:34:56Z",
  "lastActivity": "2026-06-01T12:45:00Z",
  "messageCount": 12
}

GET /api/sessions/{sessionId}/history
Response 200:
{
  "sessionId": "uuid",
  "messages": [
    {"role": "user", "content": "...", "timestamp": "..."},
    {"role": "assistant", "content": "...", "timestamp": "..."}
  ]
}

DELETE /api/sessions/{sessionId}
Response 204
```

#### Avatar Endpoints

```http
GET /api/avatar/info
Response 200:
{
  "name": "Олена Петренко",
  "role": "Консультант приймальної комісії",
  "imageUrl": "/static/avatar.jpg",
  "available": true,
  "voice": "mykyta"
}

GET /api/avatar/webrtc/config
Response 200:
{
  "iceServers": [
    {"urls": "stun:stun.l.google.com:19302"}
  ],
  "signalingUrl": "ws://backend:8000/ws/avatar"
}
```

### WebSocket Endpoints

```
WS /ws/sessions/{session_id}
WS /ws/avatar
WS /ws/voice/{session_id}
```

---

## 🚀 main.py - FastAPI Application

```python
# backend/main.py
from fastapi import FastAPI, WebSocket
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager
import logging
import sys

from config import settings
from api import chat, voice, sessions, health, websocket
from services import initialize_services
from middleware.logging import LoggingMiddleware
from middleware.rate_limit import RateLimitMiddleware
from utils.logger import setup_logger

# Setup logging
setup_logger()
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup та shutdown"""
    logger.info("Starting Backend API...")
    
    # Ініціалізувати всі сервіси
    await initialize_services()
    
    # Завантажити knowledge base якщо потрібно
    from knowledge.ingestion import KnowledgeIngestion
    ingestion = KnowledgeIngestion()
    await ingestion.initialize()
    
    logger.info("Backend API ready")
    yield
    
    logger.info("Shutting down Backend API...")
    # Cleanup
    

app = FastAPI(
    title="AI Avatar Consultant API",
    description="Backend API for university admission consultant",
    version="1.0.0",
    lifespan=lifespan
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

# Custom middleware
app.add_middleware(LoggingMiddleware)
app.add_middleware(RateLimitMiddleware)

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# Include routers
app.include_router(health.router, tags=["health"])
app.include_router(chat.router, prefix="/api/chat", tags=["chat"])
app.include_router(voice.router, prefix="/api/voice", tags=["voice"])
app.include_router(sessions.router, prefix="/api/sessions", tags=["sessions"])
app.include_router(websocket.router, tags=["websocket"])


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG,
        log_level="info"
    )
```

### config.py

```python
# backend/config.py
from pydantic_settings import BaseSettings
from typing import List


class Settings(BaseSettings):
    # App
    APP_NAME: str = "AI Avatar Consultant"
    DEBUG: bool = False
    VERSION: str = "1.0.0"
    
    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    
    # CORS
    CORS_ORIGINS: List[str] = ["http://localhost:3000"]
    
    # Services
    LLM_SERVICE_URL: str = "http://llm-service:8004"
    STT_SERVICE_URL: str = "http://stt-service:8002"
    TTS_SERVICE_URL: str = "http://tts-service:8003"
    AVATAR_SERVICE_URL: str = "http://avatar-service:8001"
    VECTOR_DB_URL: str = "http://chromadb:8006"
    
    # A2A Agents
    ORCHESTRATOR_URL: str = "http://orchestrator:8000"
    FAQ_AGENT_URL: str = "http://faq-agent:8101"
    ADMISSION_AGENT_URL: str = "http://admission-agent:8102"
    FACULTY_AGENT_URL: str = "http://faculty-agent:8103"
    CAREER_AGENT_URL: str = "http://career-agent:8104"
    DOCUMENTS_AGENT_URL: str = "http://documents-agent:8105"
    
    # Redis
    REDIS_URL: str = "redis://redis:6379/0"
    SESSION_TTL: int = 3600  # 1 hour
    CACHE_TTL: int = 300  # 5 minutes
    
    # Auth
    JWT_SECRET: str = "your-secret-key-change-in-production"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    
    # Rate Limiting
    RATE_LIMIT_PER_MINUTE: int = 60
    
    # Knowledge Base
    KNOWLEDGE_DIR: str = "./knowledge/data"
    EMBEDDING_MODEL: str = "BAAI/bge-m3"
    VECTOR_COLLECTION: str = "university_kb"
    
    # LLM
    DEFAULT_MODEL: str = "llama3.1:8b-instruct-q5_K_M"
    MAX_TOKENS: int = 2048
    TEMPERATURE: float = 0.7
    
    # Avatar
    DEFAULT_SPEAKER: str = "mykyta"
    
    class Config:
        env_file = ".env"


settings = Settings()
```

---

## 💬 Chat Service

```python
# backend/services/chat_service.py
from typing import Optional, List, AsyncGenerator
import logging
import time
import uuid
from datetime import datetime

from agents.orchestrator import OrchestratorAgent
from memory.session_store import SessionStore
from memory.conversation_history import ConversationHistory
from models.requests import ChatRequest
from models.responses import ChatResponse

logger = logging.getLogger(__name__)


class ChatService:
    """
    Головний сервіс для обробки chat запитів
    Координує роботу orchestrator та agents
    """
    
    def __init__(
        self,
        orchestrator: OrchestratorAgent,
        session_store: SessionStore,
        history: ConversationHistory
    ):
        self.orchestrator = orchestrator
        self.session_store = session_store
        self.history = history
    
    async def process_chat(
        self,
        request: ChatRequest
    ) -> ChatResponse:
        """
        Обробити chat запит (non-streaming)
        """
        start_time = time.time()
        
        # 1. Отримати або створити сесію
        session_id = await self._get_or_create_session(
            session_id=request.sessionId,
            user_id=request.userId
        )
        
        # 2. Додати user message до history
        await self.history.add_message(
            session_id=session_id,
            role="user",
            content=request.message
        )
        
        # 3. Викликати orchestrator
        try:
            response_text, metadata = await self.orchestrator.process(
                message=request.message,
                session_id=session_id
            )
        except Exception as e:
            logger.error(f"Orchestrator error: {e}", exc_info=True)
            response_text = self._fallback_response()
            metadata = {"error": str(e)}
        
        # 4. Зберегти assistant response до history
        await self.history.add_message(
            session_id=session_id,
            role="assistant",
            content=response_text,
            metadata=metadata
        )
        
        # 5. Оновити session activity
        await self.session_store.update_activity(session_id)
        
        # 6. Формувати відповідь
        duration_ms = int((time.time() - start_time) * 1000)
        
        return ChatResponse(
            sessionId=session_id,
            response=response_text,
            metadata={
                **metadata,
                "durationMs": duration_ms,
                "timestamp": datetime.utcnow().isoformat()
            }
        )
    
    async def process_chat_streaming(
        self,
        request: ChatRequest
    ) -> AsyncGenerator[str, None]:
        """
        Streaming chat response
        """
        # 1. Get/create session
        session_id = await self._get_or_create_session(
            session_id=request.sessionId,
            user_id=request.userId
        )
        
        # 2. Add to history
        await self.history.add_message(
            session_id=session_id,
            role="user",
            content=request.message
        )
        
        # 3. Stream from orchestrator
        yield f"data: {{\"type\": \"start\", \"sessionId\": \"{session_id}\"}}\n\n"
        
        full_response = ""
        async for chunk in self.orchestrator.process_streaming(
            message=request.message,
            session_id=session_id
        ):
            full_response += chunk
            yield f"data: {{\"type\": \"chunk\", \"content\": {chunk!r}}}\n\n"
        
        # 4. Save to history
        await self.history.add_message(
            session_id=session_id,
            role="assistant",
            content=full_response
        )
        
        yield "data: {\"type\": \"end\"}\n\n"
    
    async def _get_or_create_session(
        self,
        session_id: Optional[str],
        user_id: Optional[str]
    ) -> str:
        """Отримати або створити нову сесію"""
        if session_id:
            # Перевірити чи існує
            exists = await self.session_store.exists(session_id)
            if exists:
                return session_id
        
        # Створити нову
        new_session_id = session_id or str(uuid.uuid4())
        await self.session_store.create(
            session_id=new_session_id,
            user_id=user_id or "anonymous"
        )
        
        logger.info(f"Created new session: {new_session_id}")
        return new_session_id
    
    def _fallback_response(self) -> str:
        """Fallback response при помилці"""
        return (
            "Вибачте, виникла технічна помилка. "
            "Будь ласка, спробуйте ще раз або зверніться "
            "до приймальної комісії за телефоном."
        )
```

---

## 🎙️ Voice Service

```python
# backend/services/voice_service.py
import base64
import logging
import time

from services.stt_service import STTService
from services.tts_service import TTSService
from services.chat_service import ChatService
from models.requests import VoiceRequest
from models.responses import VoiceResponse

logger = logging.getLogger(__name__)


class VoiceService:
    """
    Обробляє voice-to-voice розмови
    Audio → STT → Chat → TTS → Audio
    """
    
    def __init__(
        self,
        stt: STTService,
        tts: TTSService,
        chat: ChatService
    ):
        self.stt = stt
        self.tts = tts
        self.chat = chat
    
    async def process_voice_conversation(
        self,
        request: VoiceRequest
    ) -> VoiceResponse:
        """
        Повний voice-to-voice цикл
        """
        start_time = time.time()
        
        # 1. STT: Audio → Text
        user_text = await self.stt.transcribe(
            audio_bytes=request.audio,
            language="uk"
        )
        
        logger.info(f"User said: {user_text}")
        
        if not user_text.strip():
            return VoiceResponse(
                userText="",
                response="Я вас не почув. Повторіть, будь ласка.",
                audio="",
                metadata={"error": "empty_transcription"}
            )
        
        # 2. Chat: Text → Response
        from models.requests import ChatRequest
        chat_request = ChatRequest(
            message=user_text,
            sessionId=request.sessionId,
            userId=request.userId
        )
        chat_response = await self.chat.process_chat(chat_request)
        
        response_text = chat_response.response
        
        logger.info(f"Agent response: {response_text}")
        
        # 3. TTS: Text → Audio
        audio_bytes = await self.tts.synthesize(
            text=response_text,
            speaker=request.speaker or "mykyta"
        )
        
        # 4. Encode audio
        audio_base64 = base64.b64encode(audio_bytes).decode('utf-8')
        
        duration_ms = int((time.time() - start_time) * 1000)
        
        return VoiceResponse(
            userText=user_text,
            response=response_text,
            audio=audio_base64,
            audioFormat="wav",
            metadata={
                **chat_response.metadata,
                "totalDurationMs": duration_ms,
                "sttTimeMs": chat_response.metadata.get("sttTimeMs"),
                "llmTimeMs": chat_response.metadata.get("llmTimeMs"),
                "ttsTimeMs": chat_response.metadata.get("ttsTimeMs")
            }
        )
```

---

## 🔌 API Routers

### chat.py

```python
# backend/api/chat.py
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
import logging

from models.requests import ChatRequest
from models.responses import ChatResponse
from services.chat_service import ChatService
from dependencies import get_chat_service

router = APIRouter()
logger = logging.getLogger(__name__)


@router.post("/", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    chat_service: ChatService = Depends(get_chat_service)
):
    """
    Обробити chat повідомлення (non-streaming)
    """
    try:
        response = await chat_service.process_chat(request)
        return response
    except Exception as e:
        logger.error(f"Chat error: {e}", exc_info=True)
        raise HTTPException(500, str(e))


@router.post("/stream")
async def chat_stream(
    request: ChatRequest,
    chat_service: ChatService = Depends(get_chat_service)
):
    """
    Streaming chat response через Server-Sent Events
    """
    async def generate():
        async for chunk in chat_service.process_chat_streaming(request):
            yield chunk
    
    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no"
        }
    )
```

### voice.py

```python
# backend/api/voice.py
from fastapi import APIRouter, UploadFile, File, Form, Depends, HTTPException
import logging

from models.requests import VoiceRequest
from models.responses import VoiceResponse
from services.voice_service import VoiceService
from dependencies import get_voice_service

router = APIRouter()
logger = logging.getLogger(__name__)


@router.post("/transcribe")
async def transcribe_audio(
    audio: UploadFile = File(...),
    language: str = Form(default="uk")
):
    """Транскрибувати аудіо файл"""
    from services.stt_service import STTService
    from dependencies import get_stt_service
    
    stt = get_stt_service()
    audio_bytes = await audio.read()
    
    text = await stt.transcribe(audio_bytes, language)
    
    return {
        "text": text,
        "language": language
    }


@router.post("/synthesize")
async def synthesize_speech(
    text: str,
    speaker: str = "mykyta"
):
    """Синтезувати мовлення"""
    from services.tts_service import TTSService
    from dependencies import get_tts_service
    
    tts = get_tts_service()
    audio_bytes = await tts.synthesize(text, speaker)
    
    from fastapi.responses import Response
    return Response(
        content=audio_bytes,
        media_type="audio/wav"
    )


@router.post("/conversation", response_model=VoiceResponse)
async def voice_conversation(
    audio: UploadFile = File(...),
    sessionId: str = Form(...),
    userId: str = Form(default=None),
    speaker: str = Form(default="mykyta"),
    voice_service: VoiceService = Depends(get_voice_service)
):
    """
    Повний voice-to-voice цикл
    Audio → STT → Chat → TTS → Audio
    """
    try:
        audio_bytes = await audio.read()
        
        request = VoiceRequest(
            audio=audio_bytes,
            sessionId=sessionId,
            userId=userId,
            speaker=speaker
        )
        
        response = await voice_service.process_voice_conversation(request)
        return response
        
    except Exception as e:
        logger.error(f"Voice conversation error: {e}", exc_info=True)
        raise HTTPException(500, str(e))
```

### sessions.py

```python
# backend/api/sessions.py
from fastapi import APIRouter, Depends, HTTPException
from typing import Optional
import logging

from models.requests import CreateSessionRequest
from models.responses import SessionResponse, SessionHistoryResponse
from memory.session_store import SessionStore
from memory.conversation_history import ConversationHistory
from dependencies import get_session_store, get_history

router = APIRouter()
logger = logging.getLogger(__name__)


@router.post("/", response_model=SessionResponse, status_code=201)
async def create_session(
    request: CreateSessionRequest,
    session_store: SessionStore = Depends(get_session_store)
):
    """Створити нову сесію"""
    import uuid
    
    session_id = str(uuid.uuid4())
    await session_store.create(
        session_id=session_id,
        user_id=request.userId or "anonymous",
        metadata=request.metadata
    )
    
    return SessionResponse(
        sessionId=session_id,
        userId=request.userId,
        websocketUrl=f"ws://localhost:8000/ws/sessions/{session_id}"
    )


@router.get("/{session_id}", response_model=SessionResponse)
async def get_session(
    session_id: str,
    session_store: SessionStore = Depends(get_session_store)
):
    """Отримати інформацію про сесію"""
    session = await session_store.get(session_id)
    if not session:
        raise HTTPException(404, "Session not found")
    return session


@router.get("/{session_id}/history")
async def get_session_history(
    session_id: str,
    history: ConversationHistory = Depends(get_history)
):
    """Отримати історію розмови"""
    messages = await history.get_messages(session_id)
    return {
        "sessionId": session_id,
        "messages": messages
    }


@router.delete("/{session_id}", status_code=204)
async def delete_session(
    session_id: str,
    session_store: SessionStore = Depends(get_session_store)
):
    """Видалити сесію"""
    await session_store.delete(session_id)
```

---

## 🔌 WebSocket Real-time

```python
# backend/api/websocket.py
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
import json
import logging
import asyncio
from typing import Dict

from services.voice_pipeline import VoicePipeline

logger = logging.getLogger(__name__)
router = APIRouter()


class ConnectionManager:
    """Управління WebSocket з'єднаннями"""
    
    def __init__(self):
        self.active_connections: Dict[str, WebSocket] = {}
    
    async def connect(self, session_id: str, websocket: WebSocket):
        await websocket.accept()
        self.active_connections[session_id] = websocket
        logger.info(f"WebSocket connected: {session_id}")
    
    def disconnect(self, session_id: str):
        if session_id in self.active_connections:
            del self.active_connections[session_id]
            logger.info(f"WebSocket disconnected: {session_id}")
    
    async def send_message(self, session_id: str, message: dict):
        if session_id in self.active_connections:
            websocket = self.active_connections[session_id]
            await websocket.send_json(message)


manager = ConnectionManager()


@router.websocket("/ws/sessions/{session_id}")
async def websocket_session(
    websocket: WebSocket,
    session_id: str
):
    """
    WebSocket для real-time chat
    """
    await manager.connect(session_id, websocket)
    
    try:
        while True:
            # Receive message
            data = await websocket.receive_text()
            message = json.loads(data)
            
            msg_type = message.get("type")
            
            if msg_type == "chat":
                # Process chat message
                response = await process_chat_message(
                    session_id=session_id,
                    message=message.get("content", "")
                )
                
                await websocket.send_json({
                    "type": "chat_response",
                    "content": response["text"],
                    "metadata": response["metadata"]
                })
            
            elif msg_type == "ping":
                await websocket.send_json({"type": "pong"})
            
            else:
                await websocket.send_json({
                    "type": "error",
                    "message": f"Unknown message type: {msg_type}"
                })
    
    except WebSocketDisconnect:
        manager.disconnect(session_id)
    except Exception as e:
        logger.error(f"WebSocket error: {e}", exc_info=True)
        manager.disconnect(session_id)


@router.websocket("/ws/voice/{session_id}")
async def websocket_voice(
    websocket: WebSocket,
    session_id: str
):
    """
    WebSocket для real-time voice streaming
    """
    await manager.connect(session_id, websocket)
    
    try:
        # Ініціалізувати voice pipeline
        pipeline = VoicePipeline(session_id=session_id)
        
        while True:
            # Receive audio chunk
            data = await websocket.receive_bytes()
            
            # Process through pipeline
            result = await pipeline.process_chunk(data)
            
            if result:
                # Send response
                await websocket.send_json({
                    "type": "transcription",
                    "text": result.get("text", ""),
                    "is_final": result.get("is_final", False)
                })
            
            # Check if utterance is complete
            if pipeline.is_utterance_complete():
                # Generate response
                response = await pipeline.generate_response()
                
                # Send text
                await websocket.send_json({
                    "type": "response",
                    "text": response["text"]
                })
                
                # Send audio
                if response.get("audio"):
                    await websocket.send_bytes(response["audio"])
    
    except WebSocketDisconnect:
        manager.disconnect(session_id)
    except Exception as e:
        logger.error(f"WebSocket voice error: {e}", exc_info=True)
        manager.disconnect(session_id)


async def process_chat_message(session_id: str, message: str) -> dict:
    """Обробити chat message"""
    from services.chat_service import ChatService
    from models.requests import ChatRequest
    
    chat_service = ChatService(...)
    
    request = ChatRequest(
        message=message,
        sessionId=session_id
    )
    
    response = await chat_service.process_chat(request)
    
    return {
        "text": response.response,
        "metadata": response.metadata
    }
```

---

## 💾 Memory та Session Management

### Session Store (Redis)

```python
# backend/memory/session_store.py
import redis.asyncio as redis
import json
import logging
from typing import Optional, Dict, Any
from datetime import datetime

from config import settings

logger = logging.getLogger(__name__)


class SessionStore:
    """
    Redis-based session storage
    """
    
    def __init__(self):
        self.redis_client: Optional[redis.Redis] = None
    
    async def connect(self):
        """Підключитися до Redis"""
        self.redis_client = redis.from_url(
            settings.REDIS_URL,
            encoding="utf-8",
            decode_responses=True
        )
        logger.info("Connected to Redis")
    
    async def disconnect(self):
        if self.redis_client:
            await self.redis_client.close()
    
    async def create(
        self,
        session_id: str,
        user_id: str,
        metadata: Optional[Dict] = None
    ):
        """Створити нову сесію"""
        session_data = {
            "sessionId": session_id,
            "userId": user_id,
            "createdAt": datetime.utcnow().isoformat(),
            "lastActivity": datetime.utcnow().isoformat(),
            "messageCount": 0,
            "metadata": json.dumps(metadata or {})
        }
        
        await self.redis_client.hset(
            f"session:{session_id}",
            mapping=session_data
        )
        await self.redis_client.expire(
            f"session:{session_id}",
            settings.SESSION_TTL
        )
        
        logger.info(f"Session created: {session_id}")
    
    async def get(self, session_id: str) -> Optional[Dict]:
        """Отримати дані сесії"""
        data = await self.redis_client.hgetall(f"session:{session_id}")
        if not data:
            return None
        
        if "metadata" in data:
            data["metadata"] = json.loads(data["metadata"])
        
        return data
    
    async def exists(self, session_id: str) -> bool:
        """Перевірити чи існує сесія"""
        return bool(await self.redis_client.exists(f"session:{session_id}"))
    
    async def update_activity(self, session_id: str):
        """Оновити час останньої активності"""
        await self.redis_client.hset(
            f"session:{session_id}",
            "lastActivity",
            datetime.utcnow().isoformat()
        )
        # Оновити TTL
        await self.redis_client.expire(
            f"session:{session_id}",
            settings.SESSION_TTL
        )
        
        # Increment message count
        await self.redis_client.hincrby(
            f"session:{session_id}",
            "messageCount",
            1
        )
    
    async def delete(self, session_id: str):
        """Видалити сесію"""
        await self.redis_client.delete(f"session:{session_id}")
        # Також видалити history
        await self.redis_client.delete(f"history:{session_id}")
```

### Conversation History

```python
# backend/memory/conversation_history.py
import redis.asyncio as redis
import json
import logging
from typing import List, Dict, Optional
from datetime import datetime

from config import settings

logger = logging.getLogger(__name__)


class ConversationHistory:
    """
    Зберігання історії розмов в Redis
    """
    
    MAX_HISTORY = 50  # Максимум повідомлень в історії
    
    def __init__(self):
        self.redis_client: Optional[redis.Redis] = None
    
    async def connect(self):
        self.redis_client = redis.from_url(
            settings.REDIS_URL,
            encoding="utf-8",
            decode_responses=True
        )
    
    async def add_message(
        self,
        session_id: str,
        role: str,
        content: str,
        metadata: Optional[Dict] = None
    ):
        """Додати повідомлення до історії"""
        message = {
            "role": role,
            "content": content,
            "timestamp": datetime.utcnow().isoformat(),
            "metadata": json.dumps(metadata or {})
        }
        
        # Використати Redis List
        await self.redis_client.rpush(
            f"history:{session_id}",
            json.dumps(message)
        )
        
        # Обмежити розмір (залишити тільки останні MAX_HISTORY)
        await self.redis_client.ltrim(
            f"history:{session_id}",
            -self.MAX_HISTORY,
            -1
        )
        
        # TTL
        await self.redis_client.expire(
            f"history:{session_id}",
            settings.SESSION_TTL
        )
    
    async def get_messages(
        self,
        session_id: str,
        limit: Optional[int] = None
    ) -> List[Dict]:
        """Отримати історію повідомлень"""
        limit = limit or self.MAX_HISTORY
        
        messages_json = await self.redis_client.lrange(
            f"history:{session_id}",
            -limit,
            -1
        )
        
        messages = []
        for msg_json in messages_json:
            msg = json.loads(msg_json)
            if "metadata" in msg:
                msg["metadata"] = json.loads(msg["metadata"])
            messages.append(msg)
        
        return messages
    
    async def clear_history(self, session_id: str):
        """Очистити історію"""
        await self.redis_client.delete(f"history:{session_id}")
    
    async def get_context_for_llm(
        self,
        session_id: str,
        max_messages: int = 10
    ) -> List[Dict]:
        """
        Отримати контекст для LLM (в форматі messages)
        """
        messages = await self.get_messages(
            session_id=session_id,
            limit=max_messages
        )
        
        return [
            {
                "role": msg["role"],
                "content": msg["content"]
            }
            for msg in messages
        ]
```

---

## 🛡️ Middleware

### Authentication

```python
# backend/middleware/auth.py
from fastapi import HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import jwt
from datetime import datetime, timedelta
from typing import Optional

from config import settings

security = HTTPBearer()


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    """Створити JWT token"""
    to_encode = data.copy()
    
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(
            minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
        )
    
    to_encode.update({"exp": expire})
    
    encoded_jwt = jwt.encode(
        to_encode,
        settings.JWT_SECRET,
        algorithm=settings.JWT_ALGORITHM
    )
    
    return encoded_jwt


async def verify_token(
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> dict:
    """Перевірити JWT token"""
    try:
        payload = jwt.decode(
            credentials.credentials,
            settings.JWT_SECRET,
            algorithms=[settings.JWT_ALGORITHM]
        )
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token expired"
        )
    except jwt.JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token"
        )
```

### Rate Limiting

```python
# backend/middleware/rate_limit.py
from fastapi import Request, HTTPException
from starlette.middleware.base import BaseHTTPMiddleware
import time
from collections import defaultdict
import logging

logger = logging.getLogger(__name__)


class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    Простий in-memory rate limiter
    """
    
    def __init__(self, app, requests_per_minute: int = 60):
        super().__init__(app)
        self.requests_per_minute = requests_per_minute
        self.requests = defaultdict(list)
    
    async def dispatch(self, request: Request, call_next):
        # Get client IP
        client_ip = request.client.host
        
        # Skip health checks
        if request.url.path in ["/health", "/"]:
            return await call_next(request)
        
        # Current time
        now = time.time()
        minute_ago = now - 60
        
        # Clean old requests
        self.requests[client_ip] = [
            req_time for req_time in self.requests[client_ip]
            if req_time > minute_ago
        ]
        
        # Check limit
        if len(self.requests[client_ip]) >= self.requests_per_minute:
            logger.warning(f"Rate limit exceeded for {client_ip}")
            raise HTTPException(429, "Too many requests")
        
        # Add current request
        self.requests[client_ip].append(now)
        
        # Process request
        response = await call_next(request)
        
        # Add rate limit headers
        response.headers["X-RateLimit-Limit"] = str(self.requests_per_minute)
        response.headers["X-RateLimit-Remaining"] = str(
            self.requests_per_minute - len(self.requests[client_ip])
        )
        
        return response
```

### Logging

```python
# backend/middleware/logging.py
from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
import logging
import time
import uuid

logger = logging.getLogger(__name__)


class LoggingMiddleware(BaseHTTPMiddleware):
    """
    Структуроване логування всіх запитів
    """
    
    async def dispatch(self, request: Request, call_next):
        # Generate request ID
        request_id = str(uuid.uuid4())
        request.state.request_id = request_id
        
        # Log start
        start_time = time.time()
        logger.info(
            f"Request started: {request.method} {request.url.path}",
            extra={
                "request_id": request_id,
                "method": request.method,
                "path": request.url.path,
                "client": request.client.host if request.client else None
            }
        )
        
        # Process
        try:
            response = await call_next(request)
            
            # Log end
            duration = time.time() - start_time
            logger.info(
                f"Request completed: {request.method} {request.url.path} "
                f"-> {response.status_code} in {duration:.3f}s",
                extra={
                    "request_id": request_id,
                    "status": response.status_code,
                    "duration": duration
                }
            )
            
            response.headers["X-Request-ID"] = request_id
            
            return response
            
        except Exception as e:
            duration = time.time() - start_time
            logger.error(
                f"Request failed: {request.method} {request.url.path} "
                f"-> {e} in {duration:.3f}s",
                extra={
                    "request_id": request_id,
                    "error": str(e),
                    "duration": duration
                },
                exc_info=True
            )
            raise
```

---

## 📊 Models (Pydantic)

```python
# backend/models/requests.py
from pydantic import BaseModel, Field
from typing import Optional


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=5000)
    sessionId: Optional[str] = None
    userId: Optional[str] = None
    stream: bool = False


class VoiceRequest(BaseModel):
    audio: bytes
    sessionId: str
    userId: Optional[str] = None
    speaker: Optional[str] = "mykyta"
    language: str = "uk"


class CreateSessionRequest(BaseModel):
    userId: Optional[str] = None
    metadata: dict = Field(default_factory=dict)


# backend/models/responses.py
class ChatResponse(BaseModel):
    sessionId: str
    response: str
    metadata: dict = Field(default_factory=dict)
    timestamp: str


class VoiceResponse(BaseModel):
    userText: str
    response: str
    audio: str  # base64
    audioFormat: str = "wav"
    metadata: dict = Field(default_factory=dict)


class SessionResponse(BaseModel):
    sessionId: str
    userId: str
    createdAt: str
    lastActivity: Optional[str] = None
    messageCount: int = 0
    websocketUrl: Optional[str] = None
    metadata: dict = Field(default_factory=dict)
```

---

## 🔗 Dependencies (DI)

```python
# backend/dependencies.py
from functools import lru_cache
from services.chat_service import ChatService
from services.voice_service import VoiceService
from agents.orchestrator import OrchestratorAgent
from memory.session_store import SessionStore
from memory.conversation_history import ConversationHistory
from services.llm_service import LLMServiceClient
from services.stt_service import STTServiceClient
from services.tts_service import TTSServiceClient
from config import settings

# Global instances
_session_store = None
_history = None
_orchestrator = None
_chat_service = None
_voice_service = None
_llm = None
_stt = None
_tts = None


async def initialize_services():
    """Ініціалізувати всі сервіси при startup"""
    global _session_store, _history, _orchestrator, _chat_service
    global _voice_service, _llm, _stt, _tts
    
    # Memory
    _session_store = SessionStore()
    await _session_store.connect()
    
    _history = ConversationHistory()
    await _history.connect()
    
    # External services
    _llm = LLMServiceClient(settings.LLM_SERVICE_URL)
    _stt = STTServiceClient(settings.STT_SERVICE_URL)
    _tts = TTSServiceClient(settings.TTS_SERVICE_URL)
    
    # Orchestrator
    _orchestrator = OrchestratorAgent(llm_service=_llm)
    
    # Chat service
    _chat_service = ChatService(
        orchestrator=_orchestrator,
        session_store=_session_store,
        history=_history
    )
    
    # Voice service
    _voice_service = VoiceService(
        stt=_stt,
        tts=_tts,
        chat=_chat_service
    )


def get_chat_service() -> ChatService:
    return _chat_service


def get_voice_service() -> VoiceService:
    return _voice_service


def get_session_store() -> SessionStore:
    return _session_store


def get_history() -> ConversationHistory:
    return _history


def get_stt_service() -> STTServiceClient:
    return _stt


def get_tts_service() -> TTSServiceClient:
    return _tts
```

---

## 🐳 Dockerfile

```dockerfile
# backend/Dockerfile
FROM python:3.11-slim

WORKDIR /app

# System dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy code
COPY . .

# Knowledge base data
COPY knowledge/data /app/knowledge/data

# Environment
ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/app

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2"]
```

---

## 🧪 Тестування

### Unit Test

```python
# backend/tests/test_api.py
import pytest
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_chat():
    response = client.post(
        "/api/chat/",
        json={
            "message": "Привіт!",
            "sessionId": "test-session-1"
        }
    )
    
    assert response.status_code == 200
    data = response.json()
    assert "response" in data
    assert "sessionId" in data
    assert data["sessionId"] == "test-session-1"


def test_create_session():
    response = client.post(
        "/api/sessions/",
        json={"userId": "test-user"}
    )
    
    assert response.status_code == 201
    data = response.json()
    assert "sessionId" in data
    assert "websocketUrl" in data
```

---

## 📋 TODO

- [ ] Implement full A2A protocol integration
- [ ] Add caching layer (Redis)
- [ ] Add analytics & monitoring
- [ ] Implement admin endpoints
- [ ] Add rate limiting per user
- [ ] Implement feedback mechanism
- [ ] A/B testing framework

---

**Версія**: 1.0  
**Статус**: ✅ Готово до реалізації
