# Avatar Service

Audio-driven real-time avatar animation service. Generates lip-synced avatar video
from audio input using [LivePortrait](https://github.com/Winfredy/SadTalker).

## Features

- 🎭 **Audio-driven animation** — lip-sync + head motion from audio waveform
- ⚡ **Multiple streaming modes** — REST, SSE, WebSocket, WebRTC
- 🇺🇦 **Ukrainian language support** — paired with Silero TTS
- 🖼️ **Multiple avatar presets** — easy to add custom portraits
- 🎥 **MP4 / JPEG / base64** output formats
- 🚀 **GPU-accelerated** (CUDA 12 + half precision)
- 📊 **Prometheus metrics** + structured logging

## Architecture

```
┌─────────────┐    audio     ┌──────────────────┐
│   TTS /     │─────────────▶│  Audio2Video     │
│  Backend    │              │  Pipeline        │
└─────────────┘              │                  │
                             │  1. Resample     │
                             │  2. Audio→motion │
                             │  3. LivePortrait │
                             │  4. Encode       │
                             └────────┬─────────┘
                                      │ frames
                                      ▼
                             ┌──────────────────┐
                             │  WebRTC /        │
                             │  WebSocket /     │
                             │  HTTP            │
                             └──────────────────┘
```

## Quick Start

```bash
# Build
docker build -t avatar-service .

# Run (with GPU)
docker run --gpus all -p 8001:8001 \
  -v $(pwd)/assets/avatars:/app/assets/avatars \
  -v $(pwd)/models:/app/models \
  --env-file .env \
  avatar-service
```

Then visit: http://localhost:8001/docs

## API Endpoints

### Animation

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/v1/animate/from-audio` | Upload audio file → get frames (base64) |
| `POST` | `/api/v1/animate/from-audio-base64` | Base64 audio JSON → frames |
| `POST` | `/api/v1/animate/from-audio/video` | Audio → MP4 video |
| `POST` | `/api/v1/animate/stream` | SSE streaming (frames as they render) |
| `WS`   | `/api/v1/animate/ws` | WebSocket (raw PCM audio → JPEG frames) |

### Avatars

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET`  | `/api/v1/avatars/` | List all avatars |
| `GET`  | `/api/v1/avatars/{id}` | Get avatar info |
| `POST` | `/api/v1/avatars/` | Upload new avatar (PNG/JPG/WebP) |
| `DELETE` | `/api/v1/avatars/{id}` | Delete avatar |

### WebRTC

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/v1/webrtc/sessions` | Create session |
| `POST` | `/api/v1/webrtc/sessions/{id}/offer` | SDP offer/answer |
| `POST` | `/api/v1/webrtc/sessions/{id}/ice` | ICE candidate |
| `GET`  | `/api/v1/webrtc/sessions` | List active sessions |

### Health

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET`  | `/api/v1/health/` | Liveness |
| `GET`  | `/api/v1/health/ready` | Readiness (model loaded) |
| `GET`  | `/api/v1/health/metrics` | System metrics |
| `GET`  | `/metrics` | Prometheus |

## Usage Example

### Python (REST, audio file)

```python
import httpx

with open("speech.wav", "rb") as f:
    response = httpx.post(
        "http://localhost:8001/api/v1/animate/from-audio",
        files={"audio": ("speech.wav", f, "audio/wav")},
        data={"avatar_id": "consultant_avatar", "fps": 25, "resolution": "512x512"},
        headers={"X-Internal-Token": "your-token"},
    )
result = response.json()
print(f"Generated {result['frame_count']} frames in {result['processing_time']:.2f}s")
```

### WebSocket (streaming)

```javascript
const ws = new WebSocket("ws://localhost:8001/api/v1/animate/ws");

ws.onopen = () => {
  ws.send(JSON.stringify({type: "config", avatar_id: "consultant_avatar", fps: 25}));
  // send PCM 16kHz mono int16 chunks
  ws.send(audioInt16Buffer);
  // when done:
  ws.send(JSON.stringify({type: "flush"}));
};

ws.onmessage = (e) => {
  const msg = JSON.parse(e.data);
  if (msg.type === "frame") {
    const img = new Image();
    img.src = `data:image/jpeg;base64,${msg.jpeg_base64}`;
    // ... display
  }
};
```

## Configuration

See `.env.example` for all options. Key vars:

| Var | Default | Description |
|-----|---------|-------------|
| `DEVICE` | `cuda` | `cuda` or `cpu` |
| `DEFAULT_FPS` | `25` | Output frames per second |
| `DEFAULT_RESOLUTION` | `512x512` | Output resolution |
| `DEFAULT_AVATAR` | `consultant_avatar` | Default avatar ID |
| `PRELOAD_MODEL` | `true` | Load model at startup |
| `WEBRTC_ICE_SERVERS` | Google STUN | STUN/TURN servers |

## Adding Custom Avatars

1. Place portrait image in `assets/avatars/` as PNG/JPG (preferably 512×512+, front-facing, neutral expression)
2. Reference by filename (without extension): `consultant_avatar`
3. Update metadata in `services/avatar_manager.py` → `DEFAULT_AVATARS` dict

Or upload via API:

```bash
curl -X POST http://localhost:8001/api/v1/avatars/ \
  -H "X-Internal-Token: $TOKEN" \
  -F "name=My Avatar" \
  -F "image=@portrait.png"
```

## Performance

- **RTF (real-time factor)**: ~0.3-0.5 on RTX 3080 (faster than real-time)
- **First-frame latency**: ~300ms (model warmup)
- **Concurrent sessions**: 4-8 on 16GB GPU (memory-bound)

## Development

```bash
# Install deps
pip install -r requirements.txt

# Run dev
uvicorn main:app --reload --port 8001

# Test
pytest tests/ -v
```

## License

MIT
