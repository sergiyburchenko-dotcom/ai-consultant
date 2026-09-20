# GPU Configuration for 11GB VRAM (RTX 2080 Ti, RTX 3060 12GB)

## Overview

The AI Consultant system was designed for a 16GB GPU (RTX 4080 Super).
If your server has only 11GB VRAM (RTX 2080 Ti), use the override file
`docker-compose.gpu-11gb.yml` to redistribute workload between GPU and CPU.

## VRAM Budget

| Service          | Model                        | VRAM/CPU needed |
|------------------|------------------------------|-----------------|
| **LLM (GPU)**    | Llama 3.1 8B Q4_K_M          | ~4 GB VRAM      |
| **Avatar (CPU)** | LivePortrait                 | ~6 GB RAM       |
| **STT (CPU)**    | Faster-Whisper medium.en     | ~2 GB RAM       |
| **Embed (CPU)**  | BGE-M3                       | ~1 GB RAM       |
| **Free**         |                              | ~7 GB VRAM      |

## Why this split?

- **Ollama (LLM)** is the most latency-sensitive service. Users notice
  0.5 tokens/sec (CPU) vs 30+ tokens/sec (GPU). LLM gets priority.
- **LivePortrait** runs at 1 FPS for avatar animation. On GPU it's 25 FPS,
  but 1 FPS is sufficient for lip-sync. CPU works fine.
- **Whisper** is real-time on GPU, ~3x realtime on CPU. With medium.en
  on 16 cores, 1 minute of audio takes ~20 seconds. Acceptable.
- **BGE-M3** is a small embedding model (568M params). CPU is fine.

## Setup

### 1. Install NVIDIA drivers

```bash
sudo bash scripts/server/install-nvidia.sh 535
sudo reboot
```

### 2. Verify

```bash
nvidia-smi
docker run --rm --gpus all nvidia/cuda:12.2.0-base-ubuntu22.04 nvidia-smi
```

### 3. Update .env

```bash
# /opt/ai-consultant/.env
OLLAMA_MODEL=llama3.1:8b-instruct-q4_K_M    # was Q5_K_M
WHISPER_MODEL=medium.en                      # was large-v3
EMBEDDING_MODEL=BAAI/bge-m3
```

### 4. Deploy with override

```bash
cd /opt/ai-consultant
docker compose -f docker-compose.yml -f docker-compose.gpu-11gb.yml up -d
```

## Expected Performance

| Service  | GPU (16GB)  | CPU (11GB GPU)  |
|----------|-------------|-----------------|
| LLM      | 30-50 tok/s | 30-50 tok/s     |
| Avatar   | 25 FPS      | 1-2 FPS         |
| STT      | real-time   | 3x realtime     |
| Embed    | <50ms       | <200ms          |

User experience: LLM responses feel instant, avatar animation is slightly
choppy but lip-sync works, voice transcription is slightly delayed.

## Monitoring VRAM

```bash
# Watch GPU usage
watch -n 1 nvidia-smi

# Per-container VRAM
docker stats --no-stream | grep -E 'NAME|llm-service'
```

## When to upgrade

If users complain about:
- **Avatar jitter** → upgrade to RTX 3060 12GB or RTX 4060 Ti 16GB
- **STT lag** → enable GPU for Whisper (but reduce LLM to Q3_K_M)
- **Slow LLM** → check if model is fully on GPU: `ollama ps`

## Alternative: External LLM API

If you don't need self-hosted LLM, use external API and skip GPU entirely:

```bash
# .env
LLM_BASE_URL=https://api.openai.com/v1
LLM_API_KEY=sk-...
LLM_MODEL=gpt-4o-mini
```

Cost: ~$0.50 per 1M tokens (gpt-4o-mini) — very cheap for testing.
