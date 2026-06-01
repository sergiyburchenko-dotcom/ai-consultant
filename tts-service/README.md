# TTS Service

> Text-to-Speech using [Silero TTS](https://github.com/snakers4/silero-models) з підтримкою української 🇺🇦

## Що це

TTS Service — це FastAPI сервіс для синтезу мовлення з тексту:

- **Silero v4_uk** — найкраща якість для української
- **2 українські голоси**: жіночий (`uk_ua_001`) та чіоловічий (`uk_ua_002`)
- **CPU-friendly** — не потребує GPU
- **Швидка генерація**: ~0.3-0.5 сек на 50 слів
- **Multiple formats**: WAV, MP3, Opus, PCM
- **File-based cache** — повторні запити миттєві
- **Streaming** — речення за реченням

## Структура

```
tts-service/
├── main.py                    # FastAPI app
├── Dockerfile
├── requirements.txt
├── .env.example
├── core/
│   ├── config.py
│   ├── logging.py
│   └── exceptions.py
├── services/
│   ├── tts_engine.py          # SileroTTS wrapper
│   ├── audio_handler.py       # Format conversion
│   └── cache.py               # File-based cache
├── models/
│   └── schemas.py
├── api/endpoints/
│   └── synthesize.py          # REST + streaming
└── tests/
```

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | Service info |
| `/health` | GET | Health check |
| `/v1/speakers` | GET | List available speakers |
| `/v1/tts` | POST | Synthesize (JSON with base64) |
| `/v1/tts/binary` | POST | Synthesize (direct binary) |
| `/v1/tts/stream` | POST | Stream synthesis (NDJSON) |
| `/v1/cache/stats` | GET | Cache stats |
| `/v1/cache/clear` | POST | Clear cache |

## Голоси

| ID | Мова | Стать | Ім'я |
|----|------|-------|------|
| `uk_ua_001` | 🇺🇦 Українська | Жінка | Оксана |
| `uk_ua_002` | 🇺🇦 Українська | Чоловік | Богдан |
| `ru_ru_001` | 🇷🇺 Російська | Жінка | Алена |
| `en_en_001` | 🇬🇧 Англійська | Жінка | Emma |

## Використання

### cURL — JSON
```bash
curl -X POST http://localhost:8003/v1/tts \
  -H "Content-Type: application/json" \
  -d '{
    "text": "Привіт! Як я можу допомогти з вступом до університету?",
    "speaker": "uk_ua_001",
    "speed": 1.0,
    "format": "wav"
  }' | jq
```

### cURL — binary (для аватара)
```bash
curl -X POST "http://localhost:8003/v1/tts/binary?text=Привіт!&speaker=uk_ua_001&format=wav" \
  -o output.wav
```

### cURL — streaming
```bash
curl -X POST "http://localhost:8003/v1/tts/stream?text=Привіт. Як справи?&speaker=uk_ua_001" \
  -H "Accept: application/x-ndjson"
```

### Python
```python
import httpx
import base64

response = httpx.post(
    "http://localhost:8003/v1/tts",
    json={
        "text": "Вітаю! Як я можу допомогти?",
        "speaker": "uk_ua_001",
        "speed": 1.0,
        "format": "wav",
    },
)

data = response.json()
audio_base64 = data["audio_base64"]
audio_bytes = base64.b64decode(audio_base64)

with open("output.wav", "wb") as f:
    f.write(audio_bytes)

print(f"Duration: {data['duration']:.2f}s")
print(f"Processing: {data['processing_time']:.2f}s")
```

### Streaming (речення за реченням)
```python
import httpx
import json
import base64

with httpx.stream(
    "POST",
    "http://localhost:8003/v1/tts/stream",
    params={
        "text": "Привіт. Як справи? Чим можу допомогти?",
        "speaker": "uk_ua_001",
    },
) as response:
    for line in response.iter_lines():
        data = json.loads(line)
        if data["type"] == "chunk":
            audio = base64.b64decode(data["audio"])
            # Play/process audio for sentence
            print(f"Sentence: {data['sentence']}")
        elif data["type"] == "end":
            print(f"Total: {data['total_sentences']} sentences, {data['total_duration']:.2f}s")
```

## Параметри синтезу

| Параметр | Default | Діапазон | Опис |
|----------|---------|----------|------|
| `text` | - | 1-5000 chars | Текст для синтезу |
| `speaker` | `uk_ua_001` | - | ID голосу |
| `speed` | 1.0 | 0.5-2.0 | Швидкість мовлення |
| `sample_rate` | 48000 | 8000, 16000, 24000, 48000 | Частота дискретизації |
| `format` | wav | wav, mp3, opus, pcm | Формат аудіо |
| `put_accent` | true | bool | Ставити наголоси (для укр) |
| `put_yo` | true | bool | Ставити `ьо` правильно |

## Продуктивність

| Довжина тексту | Час синтезу (CPU i9) | Аудіо |
|----------------|---------------------|-------|
| 10 слів | ~0.2s | ~3 сек |
| 50 слів | ~0.5s | ~15 сек |
| 200 слів | ~1.5s | ~60 сек |

Real-time factor (RTF): 0.05-0.15 (в 10-20x швидше real-time)

## Кеш

Автоматичний file-based cache:
- Ключ: `md5(text + speaker + speed)`
- TTL: 24 години
- Розмір: до 1 GB

```bash
# Статистика
curl http://localhost:8003/v1/cache/stats

# Очистити
curl -X POST http://localhost:8003/v1/cache/clear
```

## Запуск

### Docker Compose
```bash
make up
```

### Локально
```bash
cd tts-service
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Завантажить модель при першому запуску
cp .env.example .env
uvicorn main:app --host 0.0.0.0 --port 8003 --reload
```

## Інтеграція з avatar-service

TTS output може бути прямим входом для LivePortrait:

```python
# Backend flow:
# 1. LLM генерує текст
text = await llm.generate(...)

# 2. TTS синтезує аудіо
audio_response = await httpx.post(
    "http://tts-service:8003/v1/tts/binary",
    params={"text": text, "format": "wav"}
)
audio_bytes = audio_response.content

# 3. Avatar анімує з цим аудіо
video_response = await httpx.post(
    "http://avatar-service:8001/v1/animate",
    files={"audio": ("audio.wav", audio_bytes)},
)
video_bytes = video_response.content
```

## Troubleshooting

### Model download fails
```
ModelLoadError: Failed to load Silero model
```
- Перевірте інтернет (потрібен GitHub)
- Перезапустіть з `AUTO_DOWNLOAD_MODEL=true`

### Bad audio quality
- Спробуйте `put_accent=true` для української
- Перевірте що текст містить розділові знаки (паузи)
- Спробуйте інший `speaker`

### Slow generation
- Збільшіть `TTS_NUM_THREADS` (4-8 для CPU)
- Зменшіть `sample_rate` до 16000
- Використовуйте cache

## Обмеження

- ❌ Не може синтезувати дуже довгі тексти (>5000 chars) — split на речення
- ❌ Не підтримує SSML або prosody контроль
- ❌ Обмежений набір голосів (тільки Silero)
- ✅ Для більшого контролю: piper-tts або coqui-tts
