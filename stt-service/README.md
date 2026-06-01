# STT Service

> Speech-to-Text using [Faster-Whisper](https://github.com/SYSTRAN/faster-whisper) з CUDA підтримкою

## Що це

STT Service — це REST + WebSocket API для транскрипції аудіо в текст з підтримкою:

- **99 мов** включаючи українську 🇺🇦
- **Faster-Whisper** — оптимізована CTranslate2 версія (в 4-5x швидша)
- **Word-level timestamps** з ймовірностями
- **VAD** (Voice Activity Detection) — фільтрація тиші
- **Multi-format output**: JSON, Text, SRT, VTT, TSV
- **WebSocket streaming** для real-time транскрипції

## Структура

```
stt-service/
├── main.py                    # FastAPI app
├── Dockerfile
├── requirements.txt
├── .env.example
├── core/
│   ├── config.py              # Settings
│   ├── logging.py
│   └── exceptions.py
├── services/
│   ├── transcriber.py         # WhisperTranscriber
│   └── audio_processor.py     # Audio format conversion, resampling
├── models/
│   └── schemas.py             # Pydantic schemas
├── api/endpoints/
│   └── transcribe.py          # REST + WebSocket
└── tests/
```

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | Service info |
| `/health` | GET | Detailed health |
| `/health/ready` | GET | Readiness probe |
| `/v1/transcribe` | POST | Transcribe uploaded file (multipart) |
| `/v1/transcribe_url` | POST | Transcribe from URL |
| `/v1/ws` | WS | WebSocket streaming |

## Підтримувані формати

**Input**: WAV, MP3, OGG, FLAC, M4A, Opus, WebM, MP4

**Output**: 
- `json` — повний результат з сегментами та timestamps
- `text` — plain text
- `srt` — SubRip subtitles
- `vtt` — WebVTT
- `tsv` — tab-separated

## Приклади використання

### cURL — файл
```bash
curl -X POST http://localhost:8002/v1/transcribe \
  -F "audio_file=@sample.wav" \
  -F "language=uk" \
  -F "output_format=json" \
  -F "word_timestamps=true"
```

### cURL — URL
```bash
curl -X POST "http://localhost:8002/v1/transcribe_url?audio_url=https://example.com/audio.wav&language=uk"
```

### Python
```python
import httpx

with open("audio.wav", "rb") as f:
    response = httpx.post(
        "http://localhost:8002/v1/transcribe",
        files={"audio_file": ("audio.wav", f, "audio/wav")},
        data={
            "language": "uk",
            "word_timestamps": "true",
            "output_format": "json",
        },
    )

result = response.json()
print(result["text"])
for seg in result["segments"]:
    print(f"[{seg['start']:.2f}-{seg['end']:.2f}] {seg['text']}")
```

### WebSocket streaming
```python
import asyncio
import websockets
import json

async def stream_audio():
    uri = "ws://localhost:8002/v1/ws"
    async with websockets.connect(uri) as ws:
        # Configure
        await ws.send(json.dumps({
            "type": "config",
            "language": "uk",
            "word_timestamps": True,
        }))

        # Send audio chunks (16kHz, 16-bit PCM, mono)
        with open("audio.pcm", "rb") as f:
            while chunk := f.read(32000):  # 1 second chunks
                await ws.send(chunk)

        # Get transcription
        await ws.send(json.dumps({"type": "transcribe"}))

        while True:
            msg = await ws.recv()
            data = json.loads(msg)
            if data["type"] == "transcript" and data.get("is_final"):
                print(data["text"])
                break

asyncio.run(stream_audio())
```

## Моделі

| Модель | VRAM | Швидкість | Якість |
|--------|------|-----------|--------|
| tiny | 1 GB | 32x | ⭐⭐ |
| base | 1 GB | 16x | ⭐⭐⭐ |
| small | 2 GB | 6x | ⭐⭐⭐⭐ |
| medium | 5 GB | 2x | ⭐⭐⭐⭐⭐ |
| **large-v3** | **10 GB** | **1x** | **⭐⭐⭐⭐⭐+** |
| distil-large-v3 | 6 GB | 2x | ⭐⭐⭐⭐⭐ |

**Рекомендовано**: `large-v3` для української (найкраща якість)

Змінити модель:
```bash
# .env
WHISPER_MODEL=large-v3
WHISPER_COMPUTE_TYPE=float16  # int8 для меншого VRAM
```

## Параметри

| Параметр | Default | Опис |
|----------|---------|------|
| `language` | auto | Код мови (`uk`, `en`, ...) |
| `task` | transcribe | `transcribe` або `translate` (в English) |
| `beam_size` | 5 | Beam search width (1-10) |
| `best_of` | 5 | Number of candidates (1-10) |
| `temperature` | 0.0 | Sampling temperature (0=greedy) |
| `initial_prompt` | "" | Initial prompt for context |
| `word_timestamps` | true | Per-word timing |
| `vad_filter` | true | Voice activity detection |

## VAD (Voice Activity Detection)

Використовується [Silero VAD](https://github.com/snakers4/silero-vad) для:
- ✅ Видалення тиші на початку/в кінці
- ✅ Розділення мовлення на сегменти
- ✅ Зменшення часу обробки

Параметри:
- `VAD_THRESHOLD` (0.5) — поріг впевненості
- `VAD_MIN_SILENCE_DURATION_MS` (500) — мінімальна пауза
- `VAD_SPEECH_PAD_MS` (300) — padding навколо мовлення

## Продуктивність

| Аудіо | GPU (RTX 4090) | CPU (i9) |
|-------|----------------|----------|
| 1 хв (large-v3) | 2-3 сек | 30-60 сек |
| 5 хв (large-v3) | 10-15 сек | 2-3 хв |
| 1 хв (small) | <1 сек | 5-10 сек |

Real-time factor (RTF): 0.05-0.3 для large-v3 на GPU

## Запуск

### Docker Compose
```bash
make up
```

### Локально
```bash
cd stt-service
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Потрібен ffmpeg та CUDA toolkit (для GPU)
cp .env.example .env
uvicorn main:app --host 0.0.0.0 --port 8002 --reload
```

## Завантаження моделі

При першому запуску автоматично завантажує модель (3-10 GB).

Або заздалегідь:
```bash
python -c "from faster_whisper import WhisperModel; WhisperModel('large-v3')"
```

## Тестування

```bash
# Перевірка
curl http://localhost:8002/health

# Тест з файлом
curl -X POST http://localhost:8002/v1/transcribe \
  -F "audio_file=@test.wav" \
  -F "language=uk" | jq

# Автотести
pytest tests/ -v
```

## Підтримувані мови (повний список)

99 мов: uk, en, ru, de, fr, es, it, pl, pt, ja, zh, ko, ar, hi, tr, nl, cs, sv, fi, no, da, el, he, id, ms, ro, sk, sl, th, vi, bg, hu, ...

## Troubleshooting

### CUDA not available
```
WARNING: CUDA not available, falling back to CPU
```
- Перевірте `nvidia-smi`
- Перевірте Docker runtime: `runtime: nvidia`
- Або використовуйте `WHISPER_DEVICE=cpu`

### Model download fails
```
ModelLoadError: Failed to download model
```
- Перевірте інтернет
- Спробуйте меншу модель (`WHISPER_MODEL=small`)
- Pre-download в Dockerfile з `PRELOAD_MODEL=true`

### Out of memory
```
RuntimeError: CUDA out of memory
```
- Використовуйте `WHISPER_COMPUTE_TYPE=int8`
- Використовуйте меншу модель
- Зменшіть `WHISPER_BEAM_SIZE`
