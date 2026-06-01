# Специфікація: A2A Communication Protocols - Деталі

## 📋 Зміст

1. [A2A Protocol Specification](#a2a-protocol-specification)
2. [Message Format Reference](#message-format-reference)
3. [Agent Card Schema](#agent-card-schema)
4. [Task Lifecycle](#task-lifecycle)
5. [Operations Reference](#operations-reference)
6. [Transport Bindings](#transport-bindings)
7. [Security Model](#security-model)
8. [Error Handling](#error-handling)
9. [Implementation Examples](#implementation-examples)
10. [Testing A2A Agents](#testing-a2a-agents)

---

## 🔌 A2A Protocol Specification

### Версія: 1.0.0

Специфікація базується на [A2A Protocol v1.0.0](https://a2a-protocol.org/).

### Основні Принципи

| # | Принцип | Опис |
|---|---------|------|
| 1 | **Simple** | Використовує існуючі стандарти (HTTP, JSON-RPC, SSE) |
| 2 | **Enterprise Ready** | Auth, security, privacy, monitoring |
| 3 | **Async First** | Long-running tasks з polling/subscription |
| 4 | **Modality Agnostic** | Text, file, structured data exchange |
| 5 | **Opaque Execution** | Агенти не розкривають внутрішню логіку |

---

## 📨 Message Format Reference

### Message Schema (JSON Schema)

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "A2A Message",
  "type": "object",
  "required": ["messageId", "role", "parts"],
  "properties": {
    "messageId": {
      "type": "string",
      "description": "Unique message identifier (UUID v4)",
      "pattern": "^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$"
    },
    "contextId": {
      "type": "string",
      "description": "Context identifier (groups related messages)"
    },
    "taskId": {
      "type": "string",
      "description": "Task identifier (for task-based interactions)"
    },
    "role": {
      "type": "string",
      "enum": ["user", "agent"],
      "description": "Sender role"
    },
    "parts": {
      "type": "array",
      "description": "Message content parts",
      "items": {
        "oneOf": [
          {
            "type": "object",
            "required": ["kind", "text"],
            "properties": {
              "kind": {"const": "text"},
              "text": {"type": "string"},
              "metadata": {"type": "object"}
            }
          },
          {
            "type": "object",
            "required": ["kind", "file"],
            "properties": {
              "kind": {"const": "file"},
              "file": {
                "type": "object",
                "required": ["name", "mimeType", "uri"],
                "properties": {
                  "name": {"type": "string"},
                  "mimeType": {"type": "string"},
                  "uri": {"type": "string", "format": "uri"}
                }
              }
            }
          },
          {
            "type": "object",
            "required": ["kind", "data"],
            "properties": {
              "kind": {"const": "data"},
              "data": {"type": "object"},
              "metadata": {"type": "object"}
            }
          }
        ]
      },
      "minItems": 1
    },
    "metadata": {
      "type": "object",
      "description": "Additional message metadata",
      "properties": {
        "session_id": {"type": "string"},
        "user_id": {"type": "string"},
        "language": {"type": "string"},
        "timestamp": {"type": "string", "format": "date-time"}
      }
    }
  }
}
```

### Example Messages

#### Text Message

```json
{
  "messageId": "550e8400-e29b-41d4-a716-446655440000",
  "contextId": "ctx-123",
  "role": "user",
  "parts": [
    {
      "kind": "text",
      "text": "Які спеціальності є на факультеті інформатики?",
      "metadata": {
        "language": "uk"
      }
    }
  ],
  "metadata": {
    "session_id": "sess-abc-123",
    "user_id": "user-456"
  }
}
```

#### Multi-Part Message (Text + File)

```json
{
  "messageId": "550e8400-e29b-41d4-a716-446655440001",
  "role": "user",
  "parts": [
    {
      "kind": "text",
      "text": "Ось мій атестат. Чи можу я вступити?"
    },
    {
      "kind": "file",
      "file": {
        "name": "atestat.pdf",
        "mimeType": "application/pdf",
        "uri": "https://example.com/files/atestat.pdf"
      }
    }
  ]
}
```

#### Data Message (Structured)

```json
{
  "messageId": "550e8400-e29b-41d4-a716-446655440002",
  "role": "agent",
  "parts": [
    {
      "kind": "data",
      "data": {
        "specialties": [
          {"code": "121", "name": "Інженерія програмного забезпечення"},
          {"code": "122", "name": "Комп'ютерні науки"}
        ]
      }
    }
  ]
}
```

---

## 🪪 Agent Card Schema

### Agent Card JSON Schema

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "A2A Agent Card",
  "type": "object",
  "required": ["name", "url", "version", "protocolVersion", "skills"],
  "properties": {
    "name": {
      "type": "string",
      "description": "Human-readable agent name"
    },
    "description": {
      "type": "string",
      "description": "Agent purpose and capabilities"
    },
    "url": {
      "type": "string",
      "format": "uri",
      "description": "Agent's A2A endpoint URL"
    },
    "provider": {
      "type": "object",
      "properties": {
        "organization": {"type": "string"},
        "url": {"type": "string", "format": "uri"}
      }
    },
    "version": {
      "type": "string",
      "description": "Agent version (semver)"
    },
    "documentationUrl": {
      "type": "string",
      "format": "uri"
    },
    "capabilities": {
      "type": "object",
      "properties": {
        "streaming": {
          "type": "boolean",
          "description": "Supports streaming responses via SSE"
        },
        "pushNotifications": {
          "type": "boolean",
          "description": "Supports push notifications"
        },
        "stateTransitionHistory": {
          "type": "boolean"
        },
        "extensions": {
          "type": "array",
          "items": {
            "type": "object",
            "properties": {
              "uri": {"type": "string"},
              "description": {"type": "string"},
              "required": {"type": "boolean"}
            }
          }
        }
      }
    },
    "authentication": {
      "type": "object",
      "properties": {
        "schemes": {
          "type": "array",
          "items": {
            "type": "string",
            "enum": ["api-key", "oauth2", "bearer", "mtls", "none"]
          }
        },
        "credentials": {"type": "string"},
        "oauth2": {
          "type": "object",
          "properties": {
            "authorizationUrl": {"type": "string"},
            "tokenUrl": {"type": "string"},
            "scopes": {
              "type": "object",
              "additionalProperties": {"type": "string"}
            }
          }
        }
      }
    },
    "defaultInputModes": {
      "type": "array",
      "items": {
        "type": "string",
        "enum": ["text", "audio", "image", "video", "file"]
      }
    },
    "defaultOutputModes": {
      "type": "array",
      "items": {
        "type": "string",
        "enum": ["text", "audio", "image", "video", "file"]
      }
    },
    "skills": {
      "type": "array",
      "minItems": 1,
      "items": {
        "type": "object",
        "required": ["id", "name"],
        "properties": {
          "id": {"type": "string"},
          "name": {"type": "string"},
          "description": {"type": "string"},
          "tags": {
            "type": "array",
            "items": {"type": "string"}
          },
          "examples": {
            "type": "array",
            "items": {"type": "string"},
            "description": "Example queries for this skill"
          },
          "inputModes": {
            "type": "array",
            "items": {"type": "string"}
          },
          "outputModes": {
            "type": "array",
            "items": {"type": "string"}
          }
        }
      }
    }
  }
}
```

### Example Agent Cards

#### University Orchestrator

```json
{
  "name": "University Consultant Orchestrator",
  "description": "Головний агент-консультант приймальної комісії університету",
  "url": "http://orchestrator:8000/a2a/jsonrpc",
  "provider": {
    "organization": "University IT Department",
    "url": "https://university.ua"
  },
  "version": "1.0.0",
  "protocolVersion": "1.0.0",
  "documentationUrl": "https://docs.university.ua/agents/orchestrator",
  "capabilities": {
    "streaming": true,
    "pushNotifications": false,
    "stateTransitionHistory": true,
    "extensions": []
  },
  "authentication": {
    "schemes": ["api-key"]
  },
  "defaultInputModes": ["text", "audio"],
  "defaultOutputModes": ["text"],
  "skills": [
    {
      "id": "intent_classification",
      "name": "Класифікація намірів",
      "description": "Визначення категорії питання абітурієнта",
      "tags": ["nlp", "classification", "ukrainian"],
      "examples": [
        "Які документи потрібні для вступу?",
        "Скільки коштує навчання?",
        "Розкажіть про факультет інформатики"
      ],
      "inputModes": ["text", "audio"],
      "outputModes": ["text"]
    },
    {
      "id": "agent_routing",
      "name": "Маршрутизація до спеціалістів",
      "description": "Виклик відповідного specialist agent",
      "tags": ["orchestration", "routing"],
      "examples": [
        "Виклик admission-agent для питань вступу",
        "Виклик faculty-agent для інформації про факультети"
      ]
    }
  ]
}
```

#### Admission Agent

```json
{
  "name": "Admission Requirements Agent",
  "description": "Експерт з питань вступу та спеціальностей",
  "url": "http://admission-agent:8102/a2a/jsonrpc",
  "version": "1.0.0",
  "protocolVersion": "1.0.0",
  "capabilities": {
    "streaming": true,
    "pushNotifications": false
  },
  "authentication": {
    "schemes": ["api-key"]
  },
  "defaultInputModes": ["text"],
  "defaultOutputModes": ["text"],
  "skills": [
    {
      "id": "admission_requirements",
      "name": "Вимоги до вступу",
      "description": "Інформація про вимоги до абітурієнтів",
      "tags": ["admission", "requirements", "ukrainian"],
      "examples": [
        "Які документи потрібні для вступу?",
        "Який мінімальний бал НМТ?",
        "Які є пільги для вступу?"
      ]
    },
    {
      "id": "specialties_info",
      "name": "Інформація про спеціальності",
      "description": "Деталі про спеціальності та напрямки",
      "tags": ["specialties", "programs"],
      "examples": [
        "Які є спеціальності з IT?",
        "Що вивчають на комп'ютерних науках?",
        "Скільки триває навчання?"
      ]
    },
    {
      "id": "admission_deadlines",
      "name": "Дедлайни подачі",
      "description": "Терміни подачі документів",
      "tags": ["deadlines", "dates"],
      "examples": [
        "Коли початок прийому документів?",
        "Коли закінчується прийом?",
        "Коли зарахування?"
      ]
    },
    {
      "id": "passing_scores",
      "name": "Прохідні бали",
      "description": "Прохідні бали минулих років",
      "tags": ["scores", "competition"],
      "examples": [
        "Який прохідний бал на комп'ютерні науки?",
        "Скільки балів потрібно для бюджету?"
      ]
    }
  ]
}
```

---

## 🔄 Task Lifecycle

### Task Object

```json
{
  "id": "task-uuid",
  "contextId": "ctx-uuid",
  "status": {
    "state": "working",
    "message": "Обробляю запит...",
    "timestamp": "2026-06-01T12:34:56Z"
  },
  "artifacts": [...],
  "history": [...],
  "metadata": {}
}
```

### State Machine

```
┌──────────────┐
│  submitted   │  (Task created)
└──────┬───────┘
       │
       ▼
┌──────────────┐
│   working    │  (Agent processing)
└──────┬───────┘
       │
       ├──► ┌─────────┐
       │    │ failed  │  (Error occurred)
       │    └─────────┘
       │
       ├──► ┌──────────┐
       │    │ canceled │  (User canceled)
       │    └──────────┘
       │
       ├──► ┌──────────┐
       │    │ rejected │  (Agent rejected)
       │    └──────────┘
       │
       ▼
┌──────────────┐
│  completed   │  (Successfully completed)
└──────────────┘
```

### State Transitions

```json
{
  "states": {
    "submitted": {
      "description": "Task accepted but not started",
      "terminal": false,
      "transitions": ["working", "failed", "canceled", "rejected"]
    },
    "working": {
      "description": "Task is being processed",
      "terminal": false,
      "transitions": ["completed", "failed", "canceled"]
    },
    "completed": {
      "description": "Task completed successfully",
      "terminal": true,
      "transitions": []
    },
    "failed": {
      "description": "Task failed due to error",
      "terminal": true,
      "transitions": []
    },
    "canceled": {
      "description": "Task canceled by user",
      "terminal": true,
      "transitions": []
    },
    "rejected": {
      "description": "Task rejected by agent (e.g., unsupported)",
      "terminal": true,
      "transitions": []
    }
  }
}
```

### Task Object Schema

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "A2A Task",
  "type": "object",
  "required": ["id", "status"],
  "properties": {
    "id": {
      "type": "string",
      "description": "Unique task identifier"
    },
    "contextId": {
      "type": "string",
      "description": "Context identifier"
    },
    "status": {
      "type": "object",
      "required": ["state", "timestamp"],
      "properties": {
        "state": {
          "type": "string",
          "enum": ["submitted", "working", "completed", "failed", "canceled", "rejected"]
        },
        "message": {"type": "string"},
        "timestamp": {"type": "string", "format": "date-time"}
      }
    },
    "artifacts": {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "name": {"type": "string"},
          "description": {"type": "string"},
          "parts": {
            "type": "array",
            "items": {
              "type": "object",
              "properties": {
                "kind": {"type": "string"},
                "text": {"type": "string"},
                "file": {"type": "object"},
                "data": {"type": "object"}
              }
            }
          }
        }
      }
    },
    "history": {
      "type": "array",
      "description": "Message history for this task",
      "items": {
        "type": "object",
        "properties": {
          "messageId": {"type": "string"},
          "role": {"type": "string"},
          "parts": {"type": "array"},
          "timestamp": {"type": "string"}
        }
      }
    },
    "metadata": {"type": "object"}
  }
}
```

---

## 🛠️ Operations Reference

### 1. Send Message (Request/Response)

**JSON-RPC Method**: `SendMessage`

**Request**:
```json
{
  "jsonrpc": "2.0",
  "id": "request-123",
  "method": "SendMessage",
  "params": {
    "message": {
      "messageId": "msg-uuid",
      "role": "user",
      "parts": [
        {
          "kind": "text",
          "text": "Які спеціальності є?"
        }
      ]
    },
    "contextId": "ctx-uuid",
    "configuration": {
      "blocking": true,
      "acceptedOutputModes": ["text"]
    }
  }
}
```

**Response (Blocking)**:
```json
{
  "jsonrpc": "2.0",
  "id": "request-123",
  "result": {
    "task": {
      "id": "task-uuid",
      "contextId": "ctx-uuid",
      "status": {
        "state": "completed",
        "timestamp": "2026-06-01T12:34:56Z"
      },
      "artifacts": [
        {
          "name": "response",
          "parts": [
            {
              "kind": "text",
              "text": "Є 15 спеціальностей: ..."
            }
          ]
        }
      ]
    }
  }
}
```

**Response (Non-blocking)**:
```json
{
  "jsonrpc": "2.0",
  "id": "request-123",
  "result": {
    "task": {
      "id": "task-uuid",
      "status": {
        "state": "working",
        "timestamp": "2026-06-01T12:34:56Z"
      }
    }
  }
}
```

### 2. Send Streaming Message (SSE)

**Method**: `SendStreamingMessage`

**Request**:
```json
{
  "jsonrpc": "2.0",
  "id": "request-124",
  "method": "SendStreamingMessage",
  "params": {
    "message": {...}
  }
}
```

**Response (Server-Sent Events)**:
```
event: status
data: {"jsonrpc":"2.0","id":"request-124","result":{"status":{"state":"working"}}}

event: message
data: {"jsonrpc":"2.0","id":"request-124","result":{"message":{"role":"agent","parts":[{"kind":"text","text":"Є "}]}}}

event: message
data: {"jsonrpc":"2.0","id":"request-124","result":{"message":{"role":"agent","parts":[{"kind":"text","text":"15 спеціальностей..."}]}}}

event: status
data: {"jsonrpc":"2.0","id":"request-124","result":{"status":{"state":"completed"}}}

event: close
data: {}
```

### 3. Get Task

**Method**: `GetTask`

**Request**:
```json
{
  "jsonrpc": "2.0",
  "id": "request-125",
  "method": "GetTask",
  "params": {
    "taskId": "task-uuid",
    "historyLength": 10
  }
}
```

**Response**:
```json
{
  "jsonrpc": "2.0",
  "id": "request-125",
  "result": {
    "id": "task-uuid",
    "contextId": "ctx-uuid",
    "status": {
      "state": "completed",
      "timestamp": "2026-06-01T12:34:56Z"
    },
    "artifacts": [...],
    "history": [...]
  }
}
```

### 4. Cancel Task

**Method**: `CancelTask`

**Request**:
```json
{
  "jsonrpc": "2.0",
  "id": "request-126",
  "method": "CancelTask",
  "params": {
    "taskId": "task-uuid"
  }
}
```

**Response**:
```json
{
  "jsonrpc": "2.0",
  "id": "request-126",
  "result": {
    "id": "task-uuid",
    "status": {
      "state": "canceled",
      "timestamp": "2026-06-01T12:35:00Z"
    }
  }
}
```

### 5. List Tasks

**Method**: `ListTasks`

**Request**:
```json
{
  "jsonrpc": "2.0",
  "id": "request-127",
  "method": "ListTasks",
  "params": {
    "contextId": "ctx-uuid",
    "status": "working",
    "pageSize": 20,
    "pageToken": "..."
  }
}
```

### 6. Subscribe to Task

**Method**: `SubscribeToTask`

**Request**:
```json
{
  "jsonrpc": "2.0",
  "id": "request-128",
  "method": "SubscribeToTask",
  "params": {
    "taskId": "task-uuid"
  }
}
```

**Response (SSE)**: Stream of status updates

### 7. Get Extended Agent Card

**Method**: `GetExtendedAgentCard`

Requires authentication. Returns additional agent details not in the public Agent Card.

---

## 🌐 Transport Bindings

### 1. JSON-RPC over HTTP

**Endpoint**: `POST /a2a/jsonrpc`

```http
POST /a2a/jsonrpc HTTP/1.1
Host: agent.example.com
Content-Type: application/json
Authorization: Bearer <api-key>

{
  "jsonrpc": "2.0",
  "id": "1",
  "method": "SendMessage",
  "params": {...}
}
```

### 2. Server-Sent Events (SSE)

**Endpoint**: `GET /a2a/stream`

```http
GET /a2a/stream?taskId=task-uuid HTTP/1.1
Host: agent.example.com
Accept: text/event-stream
```

Response format:
```
event: status
data: {...}

event: message
data: {...}
```

### 3. gRPC (опціонально)

**Proto file**: `a2a.proto`

```protobuf
syntax = "proto3";

package a2a;

service A2AService {
  rpc SendMessage(SendMessageRequest) returns (SendMessageResponse);
  rpc SendStreamingMessage(SendMessageRequest) returns (stream StreamEvent);
  rpc GetTask(GetTaskRequest) returns (Task);
  rpc CancelTask(CancelTaskRequest) returns (Task);
  rpc ListTasks(ListTasksRequest) returns (ListTasksResponse);
}

message SendMessageRequest {
  Message message = 1;
  string context_id = 2;
  Configuration configuration = 3;
}

// ... інші messages
```

### 4. HTTP+JSON/REST (Simplified)

**Endpoint**: `POST /a2a/messages`

```http
POST /a2a/messages HTTP/1.1
Content-Type: application/json

{
  "message": {...},
  "contextId": "ctx-uuid"
}
```

---

## 🔒 Security Model

### Authentication Schemes

#### 1. API Key

```http
GET /.well-known/agent-card.json HTTP/1.1
# Public endpoint - no auth required

POST /a2a/jsonrpc HTTP/1.1
Authorization: Bearer <api-key>
```

#### 2. OAuth 2.0

```http
# 1. Get token
POST /oauth/token HTTP/1.1
Content-Type: application/x-www-form-urlencoded

grant_type=client_credentials&client_id=...&client_secret=...

# 2. Use token
POST /a2a/jsonrpc HTTP/1.1
Authorization: Bearer <oauth-token>
```

#### 3. mTLS (Production)

```bash
# Generate certificates
openssl req -x509 -newkey rsa:4096 -keyout client-key.pem -out client-cert.pem \
    -days 365 -nodes -subj "/CN=client"

# Use in requests
curl --cert client-cert.pem --key client-key.pem https://agent/a2a/jsonrpc
```

### Authorization (Agent-Level)

```json
{
  "authentication": {
    "schemes": ["api-key"],
    "credentials": "endpoint-specific-credentials"
  }
}
```

### Data Privacy

| Принцип | Реалізація |
|---------|-----------|
| **Transport Encryption** | TLS 1.3 для всіх HTTP з'єднань |
| **Data in Transit** | JSON-RPC over HTTPS |
| **Data at Rest** | Encrypted volumes (LUKS/dm-crypt) |
| **PII Handling** | Log anonymization, retention policies |
| **Audit Logging** | Всі A2A calls логуються |

---

## ⚠️ Error Handling

### JSON-RPC Error Codes

```json
{
  "jsonrpc": "2.0",
  "id": "request-123",
  "error": {
    "code": -32600,
    "message": "Invalid Request",
    "data": {
      "details": "Missing required field: message.parts"
    }
  }
}
```

### Standard Error Codes

| Code | Message | Description |
|------|---------|-------------|
| -32700 | Parse error | Invalid JSON |
| -32600 | Invalid Request | Missing/invalid parameters |
| -32601 | Method not found | Unknown operation |
| -32602 | Invalid params | Wrong param types |
| -32603 | Internal error | Server-side error |
| -32000 to -32099 | Server errors | Application-specific |

### A2A-Specific Errors

| Code | Message | When |
|------|---------|------|
| -32001 | TaskNotFound | Task ID не існує |
| -32002 | TaskNotCancelable | Task вже completed/failed |
| -32003 | PushNotificationNotSupported | Agent не підтримує push |
| -32004 | UnsupportedOperation | Streaming не підтримується |
| -32005 | ContentTypeNotSupported | Непідтримуваний MIME type |
| -32006 | AuthenticationFailed | Невірний API key |
| -32007 | RateLimitExceeded | Перевищено ліміт |
| -32008 | AgentOverloaded | Agent тимчасово недоступний |

### Error Response Example

```json
{
  "jsonrpc": "2.0",
  "id": "request-129",
  "error": {
    "code": -32001,
    "message": "TaskNotFound",
    "data": {
      "taskId": "non-existent-uuid",
      "details": "Task with this ID does not exist or has been deleted"
    }
  }
}
```

---

## 💻 Implementation Examples

### Python Client

```python
# a2a_client.py
import aiohttp
import json
import asyncio
import uuid
from typing import Optional, AsyncGenerator


class A2AClient:
    """
    A2A Protocol Client (Python)
    """
    
    def __init__(
        self,
        agent_url: str,
        api_key: Optional[str] = None,
        timeout: int = 30
    ):
        self.agent_url = agent_url.rstrip("/")
        self.jsonrpc_url = f"{self.agent_url}/a2a/jsonrpc"
        self.headers = {
            "Content-Type": "application/json"
        }
        if api_key:
            self.headers["Authorization"] = f"Bearer {api_key}"
        self.timeout = aiohttp.ClientTimeout(total=timeout)
    
    async def get_agent_card(self) -> dict:
        """Отримати Agent Card"""
        card_url = f"{self.agent_url}/.well-known/agent-card.json"
        async with aiohttp.ClientSession() as session:
            async with session.get(card_url) as resp:
                if resp.status == 200:
                    return await resp.json()
                raise Exception(f"Failed to get agent card: {resp.status}")
    
    async def send_message(
        self,
        text: str,
        context_id: Optional[str] = None,
        task_id: Optional[str] = None,
        blocking: bool = True,
        metadata: Optional[dict] = None
    ) -> dict:
        """
        Send message (Request/Response)
        """
        message = {
            "messageId": str(uuid.uuid4()),
            "role": "user",
            "parts": [{"kind": "text", "text": text}],
            "metadata": metadata or {}
        }
        
        params = {
            "message": message,
            "configuration": {
                "blocking": blocking,
                "acceptedOutputModes": ["text"]
            }
        }
        
        if context_id:
            params["contextId"] = context_id
        if task_id:
            params["taskId"] = task_id
        
        request = {
            "jsonrpc": "2.0",
            "id": str(uuid.uuid4()),
            "method": "SendMessage",
            "params": params
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.post(
                self.jsonrpc_url,
                json=request,
                headers=self.headers,
                timeout=self.timeout
            ) as resp:
                data = await resp.json()
                
                if "error" in data:
                    raise A2AError(data["error"])
                
                return data["result"]
    
    async def send_streaming_message(
        self,
        text: str,
        context_id: Optional[str] = None
    ) -> AsyncGenerator[dict, None]:
        """
        Send streaming message via SSE
        """
        message = {
            "messageId": str(uuid.uuid4()),
            "role": "user",
            "parts": [{"kind": "text", "text": text}]
        }
        
        params = {
            "message": message
        }
        if context_id:
            params["contextId"] = context_id
        
        request = {
            "jsonrpc": "2.0",
            "id": str(uuid.uuid4()),
            "method": "SendStreamingMessage",
            "params": params
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.post(
                self.jsonrpc_url,
                json=request,
                headers=self.headers,
                timeout=aiohttp.ClientTimeout(total=None)
            ) as resp:
                async for line in resp.content:
                    if line:
                        line_str = line.decode("utf-8").strip()
                        if line_str.startswith("data:"):
                            data_str = line_str[5:].strip()
                            if data_str:
                                try:
                                    event = json.loads(data_str)
                                    yield event
                                except json.JSONDecodeError:
                                    pass
    
    async def get_task(
        self,
        task_id: str,
        history_length: int = 0
    ) -> dict:
        """Отримати task status"""
        request = {
            "jsonrpc": "2.0",
            "id": str(uuid.uuid4()),
            "method": "GetTask",
            "params": {
                "taskId": task_id,
                "historyLength": history_length
            }
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.post(
                self.jsonrpc_url,
                json=request,
                headers=self.headers,
                timeout=self.timeout
            ) as resp:
                data = await resp.json()
                if "error" in data:
                    raise A2AError(data["error"])
                return data["result"]
    
    async def cancel_task(self, task_id: str) -> dict:
        """Скасувати task"""
        request = {
            "jsonrpc": "2.0",
            "id": str(uuid.uuid4()),
            "method": "CancelTask",
            "params": {"taskId": task_id}
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.post(
                self.jsonrpc_url,
                json=request,
                headers=self.headers,
                timeout=self.timeout
            ) as resp:
                data = await resp.json()
                if "error" in data:
                    raise A2AError(data["error"])
                return data["result"]


class A2AError(Exception):
    """A2A Protocol Error"""
    def __init__(self, error_data: dict):
        self.code = error_data.get("code")
        self.message = error_data.get("message")
        self.data = error_data.get("data", {})
        super().__init__(f"[{self.code}] {self.message}: {self.data}")
```

### Python Server (using a2a-sdk)

```python
# a2a_server.py
from a2a_sdk import A2AServer, AgentCard, AgentExecutor
from a2a_sdk.server.handlers import DefaultRequestHandler
from a2a_sdk.server.transport import A2AHTTPHandler
from fastapi import FastAPI
import logging

logger = logging.getLogger(__name__)


class MyAgentExecutor(AgentExecutor):
    """
    Custom agent executor implementation
    """
    
    async def execute(self, context) -> dict:
        """
        Handle incoming message
        
        Args:
            context: Contains message, task_id, context_id, etc.
        
        Returns:
            Response message or task
        """
        # Extract user message
        user_text = context.message.parts[0].text
        logger.info(f"Received: {user_text}")
        
        # Process (your agent logic here)
        response_text = await self.process_message(user_text, context)
        
        # Return response
        return {
            "message": {
                "messageId": "response-uuid",
                "role": "agent",
                "parts": [
                    {
                        "kind": "text",
                        "text": response_text
                    }
                ]
            }
        }
    
    async def cancel(self, context) -> dict:
        """Handle task cancellation"""
        logger.info(f"Task canceled: {context.task_id}")
        return {
            "taskId": context.task_id,
            "status": {
                "state": "canceled",
                "timestamp": "2026-06-01T12:00:00Z"
            }
        }
    
    async def process_message(self, text: str, context) -> str:
        """Your agent logic"""
        return f"Ви сказали: {text}"


# Setup agent
agent_card = AgentCard(
    name="my-agent",
    description="Test agent",
    url="http://my-agent:8000",
    version="1.0.0",
    protocolVersion="1.0.0",
    capabilities={
        "streaming": True,
        "pushNotifications": False
    },
    skills=[
        {
            "id": "echo",
            "name": "Echo",
            "description": "Echo back the input"
        }
    ],
    defaultInputModes=["text"],
    defaultOutputModes=["text"]
)

# Create handler
handler = DefaultRequestHandler(
    executor=MyAgentExecutor(),
    agent_card=agent_card
)

# Setup server
server = A2AHTTPHandler(handler, port=8000)

# Or integrate with FastAPI
def create_app() -> FastAPI:
    app = FastAPI()
    handler.mount(app, prefix="/a2a")
    return app
```

### JavaScript Client

```typescript
// a2a-client.ts

export interface A2AMessage {
  messageId: string;
  role: 'user' | 'agent';
  parts: Array<{
    kind: 'text' | 'file' | 'data';
    text?: string;
    file?: { name: string; mimeType: string; uri: string };
    data?: any;
  }>;
  metadata?: Record<string, any>;
}

export interface A2ATask {
  id: string;
  contextId: string;
  status: {
    state: 'submitted' | 'working' | 'completed' | 'failed' | 'canceled' | 'rejected';
    message?: string;
    timestamp: string;
  };
  artifacts?: any[];
}

export class A2AClient {
  private agentUrl: string;
  private apiKey?: string;
  
  constructor(agentUrl: string, apiKey?: string) {
    this.agentUrl = agentUrl.replace(/\/$/, '');
    this.apiKey = apiKey;
  }
  
  private getHeaders(): HeadersInit {
    const headers: HeadersInit = {
      'Content-Type': 'application/json',
    };
    if (this.apiKey) {
      headers['Authorization'] = `Bearer ${this.apiKey}`;
    }
    return headers;
  }
  
  async getAgentCard(): Promise<any> {
    const response = await fetch(
      `${this.agentUrl}/.well-known/agent-card.json`
    );
    return response.json();
  }
  
  async sendMessage(
    text: string,
    contextId?: string
  ): Promise<A2ATask> {
    const message: A2AMessage = {
      messageId: crypto.randomUUID(),
      role: 'user',
      parts: [{ kind: 'text', text }],
    };
    
    const request = {
      jsonrpc: '2.0',
      id: crypto.randomUUID(),
      method: 'SendMessage',
      params: {
        message,
        contextId,
        configuration: {
          blocking: true,
          acceptedOutputModes: ['text'],
        },
      },
    };
    
    const response = await fetch(
      `${this.agentUrl}/a2a/jsonrpc`,
      {
        method: 'POST',
        headers: this.getHeaders(),
        body: JSON.stringify(request),
      }
    );
    
    const data = await response.json();
    
    if (data.error) {
      throw new Error(`A2A Error: ${data.error.message}`);
    }
    
    return data.result.task;
  }
  
  async *sendStreamingMessage(
    text: string,
    contextId?: string
  ): AsyncGenerator<string, void, unknown> {
    const message: A2AMessage = {
      messageId: crypto.randomUUID(),
      role: 'user',
      parts: [{ kind: 'text', text }],
    };
    
    const request = {
      jsonrpc: '2.0',
      id: crypto.randomUUID(),
      method: 'SendStreamingMessage',
      params: { message, contextId },
    };
    
    const response = await fetch(
      `${this.agentUrl}/a2a/jsonrpc`,
      {
        method: 'POST',
        headers: this.getHeaders(),
        body: JSON.stringify(request),
      }
    );
    
    const reader = response.body!.getReader();
    const decoder = new TextDecoder();
    let buffer = '';
    
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      
      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split('\n');
      buffer = lines.pop() || '';
      
      for (const line of lines) {
        if (line.startsWith('data: ')) {
          const data = line.slice(6);
          if (data === '[DONE]') return;
          
          try {
            const event = JSON.parse(data);
            if (event.result?.message?.parts) {
              for (const part of event.result.message.parts) {
                if (part.kind === 'text' && part.text) {
                  yield part.text;
                }
              }
            }
          } catch (e) {
            // Skip invalid JSON
          }
        }
      }
    }
  }
}
```

---

## 🧪 Testing A2A Agents

### Test Framework

```python
# tests/test_a2a.py
import pytest
import asyncio
from a2a_client import A2AClient, A2AError


@pytest.mark.asyncio
async def test_get_agent_card():
    """Тест отримання Agent Card"""
    client = A2AClient("http://localhost:8101")
    card = await client.get_agent_card()
    
    assert card["name"] == "faq-agent"
    assert card["version"] == "1.0.0"
    assert "skills" in card
    assert len(card["skills"]) > 0


@pytest.mark.asyncio
async def test_send_message_blocking():
    """Тест blocking send message"""
    client = A2AClient("http://localhost:8101")
    
    task = await client.send_message(
        text="Як працює приймальна комісія?",
        context_id="test-ctx-1"
    )
    
    assert task["status"]["state"] in ["completed", "working"]
    assert "id" in task


@pytest.mark.asyncio
async def test_send_streaming_message():
    """Тест streaming message"""
    client = A2AClient("http://localhost:8101")
    
    chunks = []
    async for chunk in client.send_streaming_message(
        text="Розкажи про факультет інформатики"
    ):
        chunks.append(chunk)
    
    assert len(chunks) > 0
    full_response = "".join(chunks)
    assert len(full_response) > 0


@pytest.mark.asyncio
async def test_error_handling():
    """Тест error handling"""
    client = A2AClient("http://localhost:8101", api_key="invalid-key")
    
    with pytest.raises(A2AError) as exc_info:
        await client.send_message(text="test")
    
    assert exc_info.value.code == -32006  # AuthenticationFailed


@pytest.mark.asyncio
async def test_orchestrator_routing():
    """Тест що orchestrator правильно маршрутизує"""
    client = A2AClient("http://localhost:8000")  # Orchestrator
    
    # Питання про вступ → admission-agent
    task1 = await client.send_message(
        text="Які документи потрібні для вступу?"
    )
    assert "admission" in str(task1.get("metadata", {}))
    
    # Питання про факультети → faculty-agent
    task2 = await client.send_message(
        text="Розкажіть про факультет інформатики"
    )
    assert "faculty" in str(task2.get("metadata", {}))
```

### A2A Inspector

A2A Inspector - офіційний інструмент для debugging agents.

```bash
# Встановити
git clone https://github.com/a2aproject/a2a-inspector.git
cd a2a-inspector
pip install -r requirements.txt

# Запустити
python -m a2a_inspector

# Відкрити http://localhost:5000
```

Inspector дозволяє:
- Переглядати Agent Card
- Тестувати SendMessage / SendStreamingMessage
- Бачити raw JSON-RPC запити/відповіді
- Debug task lifecycle

---

## 📋 Checklist для Реалізації

### Phase 1: Core Protocol
- [ ] Implement A2A server з JSON-RPC
- [ ] Implement Agent Card endpoint
- [ ] Implement SendMessage (request/response)
- [ ] Add authentication (API key)
- [ ] Basic error handling

### Phase 2: Advanced Features
- [ ] Implement SendStreamingMessage (SSE)
- [ ] Implement GetTask / CancelTask
- [ ] Add task persistence (Redis)
- [ ] Add rate limiting
- [ ] Logging та monitoring

### Phase 3: Production
- [ ] mTLS support
- [ ] OAuth 2.0 integration
- [ ] Push notifications
- [ ] Load balancing
- [ ] Auto-scaling

---

## 🔗 Корисні Посилання

| Ресурс | URL |
|--------|-----|
| **Official Spec** | https://a2a-protocol.org/latest/specification/ |
| **GitHub** | https://github.com/a2aproject/A2A |
| **Python SDK** | https://github.com/a2aproject/a2a-python |
| **JS SDK** | https://github.com/a2aproject/a2a-js |
| **Inspector** | https://github.com/a2aproject/a2a-inspector |
| **Proto Definition** | `specification/a2a.proto` |

---

**Версія**: 1.0  
**Статус**: ✅ Готово до реалізації
