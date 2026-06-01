# Agents Service

Multi-agent system for the AI university consultant. Implements the A2A (Agent-to-Agent)
protocol for inter-agent communication, using a Google ADK-style architecture with
Ollama (Llama 3.1 8B) and ChromaDB RAG.

## Architecture

```
                       ┌──────────────────┐
                       │   Orchestrator   │  ← Port 8000
                       │   (router +      │
                       │    coordinator)  │
                       └────────┬─────────┘
                                │ A2A JSON-RPC
        ┌───────────┬───────────┼───────────┬───────────┐
        ▼           ▼           ▼           ▼           ▼
   ┌────────┐  ┌────────┐  ┌────────┐  ┌────────┐  ┌────────┐
   │  FAQ   │  │Admission│  │Faculty │  │Career  │  │Documents│
   │  8101  │  │  8102   │  │  8103  │  │  8104  │  │  8105  │
   └────────┘  └────────┘  └────────┘  └────────┘  └────────┘
        │           │           │           │           │
        └───────────┴───────────┴───────────┴───────────┘
                                │
                          ChromaDB RAG
                          BGE-M3 embeddings
                          Ollama (consultant-uk)
```

## Agents

| Agent | Port | Domain | Specialization |
|-------|------|--------|----------------|
| Orchestrator | 8000 | — | Routes queries to specialists |
| FAQ | 8101 | general | University info, costs, dorms |
| Admission | 8102 | admission | Deadlines, ZNO/NMT, ratings |
| Faculty | 8103 | faculty | Specialties, programs, departments |
| Career | 8104 | career | Employment, salaries, internships |
| Documents | 8105 | documents | Required docs, apostille, translation |

## A2A Protocol

All agents expose:

- `GET /.well-known/agent.json` — Agent Card (capabilities + skills)
- `POST /a2a/json-rpc` — JSON-RPC 2.0 endpoint
- `GET /a2a/tasks/{id}/stream` — SSE streaming
- `GET /health`, `/ready`, `/metrics`

### JSON-RPC Methods

- `tasks/send` — submit task
- `tasks/get` — get task status
- `tasks/cancel` — cancel task
- `agent/card` — get agent capabilities

### Example: call orchestrator

```bash
curl -X POST http://localhost:8000/a2a/json-rpc \
  -H "Content-Type: application/json" \
  -d '{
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
  }'
```

## Quick Start

### Docker Compose

```bash
cd /path/to/Agent_consultant
docker compose up -d orchestrator faq-agent admission-agent faculty-agent career-agent documents-agent
```

### Local dev

```bash
# Install deps
pip install -r requirements.txt

# Run orchestrator
uvicorn agents.orchestrator.main:app --port 8000 --reload

# Run a specialist (in another terminal)
AGENT=faq uvicorn agents.faq.main:app --port 8101 --reload
```

## Knowledge Base

Each specialist agent has its own ChromaDB collection:

- `kb_faq` — general university info
- `kb_admission` — admission rules, deadlines
- `kb_faculty` — faculties, specialties
- `kb_career` — career, employment
- `kb_documents` — document requirements

### Ingest documents

```bash
# Place markdown/PDF files in data/kb/<domain>/
mkdir -p data/kb/faq
cp university-info.md data/kb/faq/

# Run ingestor
python -m shared.kb_ingest
```

## Development

### Adding a new specialist

1. Create `agents/<name>/{__init__.py, agent.py, main.py, card.py, system_prompt.py}`
2. Inherit from `SpecialistAgent` in `agents/specialist_base.py`
3. Add to `agents/orchestrator/config.py` → `SPECIALIST_AGENTS`
4. Add service to `docker-compose.yml`

### Custom tool

```python
from agents.base.tools import tool

class MyAgent(SpecialistAgent):
    def _register_specific_tools(self):
        @tool(name="my_tool", description="...")
        async def my_tool(arg1: str, arg2: int = 5) -> dict:
            return {"result": "..."}
        self.tools.register(my_tool)
```

## Testing

```bash
pytest tests/ -v
```

## License

MIT
