# API Reference

## Backend API (`http://localhost:8000`)

### Authentication
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/auth/register` | Register new user |
| POST | `/api/v1/auth/login` | Login (returns JWT) |
| POST | `/api/v1/auth/refresh` | Refresh JWT |
| POST | `/api/v1/auth/logout` | Logout |

### Chat
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/chat/send` | Send message (REST) |
| WS | `/api/v1/chat/ws` | WebSocket streaming |
| GET | `/api/v1/chat/history/{session_id}` | Get session history |
| GET | `/api/v1/chat/sessions` | List user sessions |
| DELETE | `/api/v1/chat/sessions/{id}` | Delete session |

### University
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/university/info` | University info |
| GET | `/api/v1/university/faculties` | List faculties |
| GET | `/api/v1/university/specialties` | List specialties |

### Tickets
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/tickets/` | Create ticket |
| GET | `/api/v1/tickets/` | List user tickets |

### Health
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Liveness |
| GET | `/ready` | Readiness |
| GET | `/metrics` | Prometheus |

## Orchestrator A2A (`http://localhost:8000/a2a`)

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/.well-known/agent.json` | Agent Card |
| POST | `/a2a/json-rpc` | JSON-RPC 2.0 |
| GET | `/a2a/tasks/{id}/stream` | SSE stream |

### JSON-RPC methods
- `tasks/send` — submit task
- `tasks/get` — get status
- `tasks/cancel` — cancel task
- `agent/card` — get capabilities

### Example
```json
{
  "jsonrpc": "2.0",
  "id": "req-1",
  "method": "tasks/send",
  "params": {
    "message": {
      "role": "user",
      "parts": [{"type": "text", "text": "Скільки коштує навчання?"}]
    },
    "sessionId": "session-123"
  }
}
```

## LLM Service (`http://localhost:8004`)

OpenAI-compatible API:

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/v1/chat/completions` | Chat (with streaming) |
| POST | `/v1/completions` | Text completion |
| POST | `/v1/embeddings` | Embeddings |
| GET | `/v1/models` | List models |
| POST | `/v1/models/pull` | Pull model |
| POST | `/v1/models/load` | Preload model |

## STT Service (`http://localhost:8002`)

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/transcribe` | File upload → text |
| WS | `/api/v1/transcribe/stream` | WebSocket streaming |
| GET | `/api/v1/models` | List Whisper models |

Output formats: JSON, SRT, VTT, TSV (set via `output` form field)

## TTS Service (`http://localhost:8003`)

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/synthesize` | Text → audio |
| GET | `/api/v1/synthesize?text=...` | Audio URL |
| GET | `/api/v1/voices` | List voices |
| GET | `/api/v1/cache/stats` | Cache statistics |

Voices: `uk_ua_001` (Оксана, female), `uk_ua_002` (Богдан, male)
Formats: WAV, MP3, Opus, PCM

## Avatar Service (`http://localhost:8001`)

### Animation
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/animate/from-audio` | Audio → frames (base64) |
| POST | `/api/v1/animate/from-audio/video` | Audio → MP4 video |
| POST | `/api/v1/animate/stream` | SSE streaming |
| WS | `/api/v1/animate/ws` | WebSocket |

### Avatars
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/avatars/` | List avatars |
| GET | `/api/v1/avatars/{id}` | Avatar info |
| POST | `/api/v1/avatars/` | Upload avatar |
| DELETE | `/api/v1/avatars/{id}` | Delete |

### WebRTC
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/webrtc/sessions` | Create session |
| POST | `/api/v1/webrtc/sessions/{id}/offer` | SDP exchange |
| POST | `/api/v1/webrtc/sessions/{id}/ice` | ICE candidate |
| DELETE | `/api/v1/webrtc/sessions/{id}` | Close |

## Error Codes

| Code | Meaning |
|------|---------|
| 200 | Success |
| 400 | Bad request (validation) |
| 401 | Unauthorized (missing/invalid token) |
| 403 | Forbidden |
| 404 | Not found |
| 413 | Payload too large |
| 415 | Unsupported media type |
| 429 | Rate limit exceeded |
| 500 | Internal server error |
| 503 | Service unavailable (model loading) |

A2A error codes: see [docs/10-a2a-protocol-details.md](docs/10-a2a-protocol-details.md)
