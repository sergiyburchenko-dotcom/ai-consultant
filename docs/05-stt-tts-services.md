# Специфікація: STT та TTS Services

## 📋 Зміст

1. [Огляд](#огляд)
2. [STT: Faster-Whisper](#stt-faster-whisper)
3. [TTS: Silero TTS](#tts-silero-tts)
4. [Архітектура Voice Pipeline](#архітектура-voice-pipeline)
5. [STT Service API](#stt-service-api)
6. [TTS Service API](#tts-service-api)
7. [Real-time Streaming](#real-time-streaming)
8. [Код реалізації](#код-реалізації)
9. [Performance Optimization](#performance-optimization)
10. [Fallback Options](#fallback-options)

---

## 🎯 Огляд

Voice pipeline забезпечує:
- **STT (Speech-to-Text)**: Розпізнавання українського мовлення
- **TTS (Text-to-Speech)**: Синтез української мови
- **VAD (Voice Activity Detection)**: Визначення активності мовлення
- **Real-time streaming**: Мінімальна затримка

### Вибір Технологій

| Component | Технологія | Чому |
|-----------|-----------|------|
| **STT** | Faster-Whisper large-v3 | Найкраща UA підтримка, швидкий, self-hosted |
| **TTS** | Silero TTS v4 | Native UA підтримка, real-time, CPU-friendly |
| **VAD** | Silero VAD | Інтегровано з TTS, точний, швидкий |

### Архітектура Voice Pipeline

```
┌──────────────────────────────────────────────────────────────────────────┐
│                     VOICE PIPELINE (Real-time)                             │
├──────────────────────────────────────────────────────────────────────────┤
│                                                                           │
│  ┌────────────┐   ┌────────────┐   ┌────────────┐   ┌────────────┐      │
│  │  Audio     │──►│  VAD       │──►│  STT       │──►│  LLM       │      │
│  │  Input     │   │  (Silero)  │   │  (Whisper) │   │  Service   │      │
│  │  (WebRTC)  │   │            │   │            │   │            │      │
│  │  16kHz PCM │   │  Detect    │   │  Transcribe│   │  Generate  │      │
│  │            │   │  speech    │   │  UA text   │   │  response  │      │
│  └────────────┘   └────────────┘   └────────────┘   └──────┬─────┘      │
│                                                               │            │
│                                                               ▼            │
│   ┌────────────┐   ┌────────────┐   ┌────────────┐   ┌────────────┐      │
│   │  Audio     │◄──│  Audio     │◄──│  TTS       │◄──│  Response  │      │
│   │  Output    │   │  Streaming │   │  (Silero)  │   │  Text      │      │
│   │  (WebRTC)  │   │            │   │            │   │            │      │
│   │            │   │            │   │  Synthesize│   │            │      │
│   │            │   │            │   │  UA speech │   │            │      │
│   └────────────┘   └────────────┘   └────────────┘   └────────────┘      │
│                                                                           │
│  Latency Budget: < 2 seconds total                                       │
│  • VAD: 50ms                                                            │
│  • STT: 300-500ms (1-2 sec audio)                                       │
│  • LLM: 800-1500ms                                                       │
│  • TTS: 200-400ms                                                        │
└──────────────────────────────────────────────────────────────────────────┘
```

---

## 🎤 STT: Faster-Whisper

### Чому Faster-Whisper?

| Перевага | Опис |
|----------|------|
| **CTranslate2 backend** | 4x швидше за оригінальний Whisper |
| **GPU accelerated** | CUDA support |
| **Excellent UA support** | large-v3 чудово розуміє українську |
| **Word-level timestamps** | Корисно для синхронізації |
| **VAD фільтр** | Вбудована фільтрація тиші |
| **Open source** | MIT License |

### Моделі Whisper

| Model | Size | VRAM | Speed | Quality |
|-------|------|------|-------|---------|
| tiny | 39M | ~1GB | 32x | ⭐⭐ |
| base | 74M | ~1GB | 16x | ⭐⭐⭐ |
| small | 244M | ~2GB | 6x | ⭐⭐⭐⭐ |
| medium | 769M | ~5GB | 2x | ⭐⭐⭐⭐⭐ |
| **large-v3** | 1550M | ~10GB | 1x | ⭐⭐⭐⭐⭐+ |
| large-v2 | 1550M | ~10GB | 1x | ⭐⭐⭐⭐⭐ |

**Рекомендація**: `large-v3` для production, `medium` для prototype (економія VRAM)

### Структура STT Service

```
stt-service/
├── Dockerfile
├── requirements.txt
├── main.py                       # FastAPI entry
├── config.py
├── stt/
│   ├── __init__.py
│   ├── whisper_engine.py        # Faster-Whisper wrapper
│   ├── audio_processor.py       # Audio preprocessing
│   ├── vad_processor.py         # VAD integration
│   └── language_detector.py     # Language detection
├── models/                       # Whisper models (auto-downloaded)
├── tests/
│   └── test_stt.py
└── scripts/
    └── benchmark.py
```

### Whisper Engine Implementation

```python
# stt-service/stt/whisper_engine.py
from faster_whisper import WhisperModel
import numpy as np
import logging
import time
from typing import Optional, List
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class TranscriptionResult:
    text: str
    language: str
    language_probability: float
    duration: float
    segments: List[dict]
    processing_time: float
    confidence: float


class WhisperEngine:
    """
    Wrapper над Faster-Whisper для STT
    """
    
    def __init__(
        self,
        model_size: str = "large-v3",
        device: str = "cuda",
        compute_type: str = "float16",
        language: str = "uk",
        task: str = "transcribe"
    ):
        self.model_size = model_size
        self.device = device
        self.compute_type = compute_type
        self.language = language
        self.task = task
        
        logger.info(f"Loading Whisper {model_size} on {device}...")
        start = time.time()
        
        self.model = WhisperModel(
            model_size,
            device=device,
            compute_type=compute_type,
            download_root="./models"
        )
        
        load_time = time.time() - start
        logger.info(f"Whisper loaded in {load_time:.1f}s")
    
    def transcribe(
        self,
        audio: np.ndarray,
        language: Optional[str] = None,
        beam_size: int = 5,
        vad_filter: bool = True,
        word_timestamps: bool = False
    ) -> TranscriptionResult:
        """
        Транскрибувати audio
        """
        start_time = time.time()
        
        # Перевірити формат
        if audio.dtype == np.int16:
            audio = audio.astype(np.float32) / 32768.0
        elif audio.dtype == np.int32:
            audio = audio.astype(np.float32) / 2147483648.0
        
        # Забезпечити mono
        if audio.ndim > 1:
            audio = audio.mean(axis=1)
        
        # Transcribe
        segments, info = self.model.transcribe(
            audio,
            language=language or self.language,
            task=self.task,
            beam_size=beam_size,
            vad_filter=vad_filter,
            word_timestamps=word_timestamps,
            vad_parameters=dict(
                min_silence_duration_ms=500,
                speech_pad_ms=300
            )
        )
        
        # Зібрати результат
        segments_list = []
        full_text = []
        total_confidence = 0.0
        
        for segment in segments:
            segments_list.append({
                "start": segment.start,
                "end": segment.end,
                "text": segment.text,
                "avg_logprob": segment.avg_logprob,
                "no_speech_prob": segment.no_speech_prob
            })
            full_text.append(segment.text)
            total_confidence += segment.avg_logprob
        
        processing_time = time.time() - start_time
        avg_confidence = (
            total_confidence / len(segments_list) 
            if segments_list else 0.0
        )
        
        result = TranscriptionResult(
            text=" ".join(full_text).strip(),
            language=info.language,
            language_probability=info.language_probability,
            duration=info.duration,
            segments=segments_list,
            processing_time=processing_time,
            confidence=avg_confidence
        )
        
        logger.info(
            f"Transcribed {info.duration:.1f}s audio in "
            f"{processing_time:.2f}s "
            f"(RTF: {processing_time/info.duration:.2f}x)"
        )
        
        return result
    
    def transcribe_streaming(
        self,
        audio_generator,
        chunk_duration: float = 2.0,
        overlap: float = 0.5
    ):
        """
        Streaming transcription з chunks
        """
        buffer = np.array([], dtype=np.float32)
        sample_rate = 16000
        chunk_size = int(chunk_duration * sample_rate)
        overlap_size = int(overlap * sample_rate)
        
        for audio_chunk in audio_generator:
            buffer = np.concatenate([buffer, audio_chunk])
            
            while len(buffer) >= chunk_size:
                # Витягти chunk
                chunk = buffer[:chunk_size]
                
                # Transcribe
                result = self.transcribe(chunk, vad_filter=False)
                
                if result.text:
                    yield {
                        "text": result.text,
                        "is_final": len(buffer) > chunk_size * 1.5,
                        "confidence": result.confidence
                    }
                
                # Зсунути buffer
                buffer = buffer[chunk_size - overlap_size:]
```

### Audio Processor

```python
# stt-service/stt/audio_processor.py
import numpy as np
import scipy.signal
import logging

logger = logging.getLogger(__name__)


class AudioProcessor:
    """
    Audio preprocessing для STT
    """
    
    def __init__(self, target_sample_rate: int = 16000):
        self.target_sample_rate = target_sample_rate
    
    def resample(
        self,
        audio: np.ndarray,
        original_sr: int
    ) -> np.ndarray:
        """Resample audio до target sample rate"""
        if original_sr == self.target_sample_rate:
            return audio
        
        # Використати scipy для resampling
        number_of_samples = int(
            len(audio) * self.target_sample_rate / original_sr
        )
        resampled = scipy.signal.resample(audio, number_of_samples)
        
        return resampled.astype(np.float32)
    
    def normalize(self, audio: np.ndarray) -> np.ndarray:
        """Нормалізувати amplitude"""
        max_val = np.abs(audio).max()
        if max_val > 0:
            return audio / max_val
        return audio
    
    def remove_silence(
        self,
        audio: np.ndarray,
        threshold: float = 0.01,
        frame_length: int = 2048
    ) -> np.ndarray:
        """Видалити тишину на початку та в кінці"""
        abs_audio = np.abs(audio)
        
        # Знайти перший/останній non-silent sample
        non_silent = np.where(abs_audio > threshold)[0]
        
        if len(non_silent) == 0:
            return audio
        
        start = max(0, non_silent[0] - frame_length)
        end = min(len(audio), non_silent[-1] + frame_length)
        
        return audio[start:end]
    
    def convert_to_mono(self, audio: np.ndarray) -> np.ndarray:
        """Конвертувати в mono якщо stereo"""
        if audio.ndim > 1:
            return audio.mean(axis=1)
        return audio
    
    def process_pipeline(
        self,
        audio: np.ndarray,
        original_sr: int,
        normalize: bool = True,
        remove_silence: bool = True
    ) -> np.ndarray:
        """Повний preprocessing pipeline"""
        # 1. Convert to mono
        audio = self.convert_to_mono(audio)
        
        # 2. Resample
        audio = self.resample(audio, original_sr)
        
        # 3. Normalize
        if normalize:
            audio = self.normalize(audio)
        
        # 4. Remove silence
        if remove_silence:
            audio = self.remove_silence(audio)
        
        return audio
```

---

## 🔊 TTS: Silero TTS

### Чому Silero TTS?

| Перевага | Опис |
|----------|------|
| **Native UA support** | Українські голоси з коробки |
| **Real-time** | Дуже швидкий synthesis |
| **CPU-friendly** | Працює без GPU |
| **High quality** | Natural-sounding |
| **Multi-speaker** | Кілька голосів |
| **MIT License** | Повністю безкоштовно |

### Українські Голоси Silero

| Speaker | Gender | Quality | Best For |
|---------|--------|---------|----------|
| `mykyta` | Male | High | Professional |
| `oleksa` | Male | High | Casual |
| `lada` | Female | High | Friendly |
| `dmytro` | Male | High | Authoritative |

### Структура TTS Service

```
tts-service/
├── Dockerfile
├── requirements.txt
├── main.py
├── config.py
├── tts/
│   ├── __init__.py
│   ├── silero_engine.py         # Silero TTS wrapper
│   ├── audio_postprocessor.py   # Audio enhancement
│   └── voice_manager.py         # Multi-voice management
├── models/                       # Silero models (auto-downloaded)
└── tests/
    └── test_tts.py
```

### Silero Engine Implementation

```python
# tts-service/tts/silero_engine.py
import torch
import numpy as np
import logging
import time
from typing import Optional, Generator
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class TTSResult:
    audio: np.ndarray
    sample_rate: int
    duration: float
    processing_time: float
    real_time_factor: float
    text: str
    speaker: str


class SileroEngine:
    """
    Wrapper над Silero TTS
    """
    
    # Доступні українські голоси
    UKRAINIAN_SPEAKERS = ["mykyta", "oleksa", "lada", "dmytro"]
    
    def __init__(
        self,
        language: str = "uk",
        speaker: str = "mykyta",
        device: str = "cpu",
        sample_rate: int = 48000
    ):
        self.language = language
        self.speaker = speaker
        self.device = device
        self.sample_rate = sample_rate
        
        logger.info(f"Loading Silero TTS (language={language}, speaker={speaker})...")
        
        # Завантажити модель
        self.model, self.example_text = torch.hub.load(
            repo_or_dir='snakers4/silero-models',
            model='silero_tts',
            language=language,
            speaker=speaker
        )
        
        self.model.to(device)
        
        logger.info(f"Silero TTS loaded on {device}")
    
    def synthesize(
        self,
        text: str,
        speaker: Optional[str] = None,
        sample_rate: Optional[int] = None,
        put_accent: bool = True,
        put_yo: bool = True
    ) -> TTSResult:
        """
        Синтезувати мовлення з тексту
        """
        start_time = time.time()
        
        # Параметри
        speaker = speaker or self.speaker
        sr = sample_rate or self.sample_rate
        
        # Перевірити чи speaker доступний
        if speaker not in self.UKRAINIAN_SPEAKERS:
            logger.warning(
                f"Speaker {speaker} not available, using {self.speaker}"
            )
            speaker = self.speaker
        
        # Перевірити sample rate
        if sr not in [8000, 24000, 48000]:
            sr = 48000
        
        # Synthesize
        audio = self.model.apply_tts(
            text=text,
            speaker=speaker,
            sample_rate=sr,
            put_accent=put_accent,
            put_yo=put_yo
        )
        
        # Convert to numpy
        audio_np = audio.cpu().numpy()
        
        processing_time = time.time() - start_time
        duration = len(audio_np) / sr
        rtf = processing_time / duration if duration > 0 else 0
        
        result = TTSResult(
            audio=audio_np,
            sample_rate=sr,
            duration=duration,
            processing_time=processing_time,
            real_time_factor=rtf,
            text=text,
            speaker=speaker
        )
        
        logger.info(
            f"TTS: {len(text)} chars -> {duration:.2f}s audio "
            f"in {processing_time:.2f}s (RTF: {rtf:.2f}x)"
        )
        
        return result
    
    def synthesize_streaming(
        self,
        text: str,
        chunk_size: int = 4096,
        speaker: Optional[str] = None
    ) -> Generator[np.ndarray, None, None]:
        """
        Streaming synthesis (chunk by chunk)
        """
        result = self.synthesize(text, speaker=speaker)
        
        for i in range(0, len(result.audio), chunk_size):
            yield result.audio[i:i + chunk_size]
    
    def synthesize_sentences(
        self,
        text: str,
        sentence_delimiters: str = ".!?",
        speaker: Optional[str] = None
    ) -> Generator[TTSResult, None, None]:
        """
        Синтезувати по реченнях (для швидшого streaming)
        """
        import re
        
        # Розділити на речення
        sentences = re.split(f'([{sentence_delimiters}])', text)
        sentences = [s.strip() for s in sentences if s.strip()]
        
        # Об'єднати пунктуацію з попереднім реченням
        current = ""
        for part in sentences:
            if part in sentence_delimiters:
                current += part
                if current.strip():
                    yield self.synthesize(current, speaker=speaker)
                current = ""
            else:
                current = part
        
        # Останнє речення
        if current.strip():
            yield self.synthesize(current, speaker=speaker)
```

### Audio Post-processor

```python
# tts-service/tts/audio_postprocessor.py
import numpy as np
import scipy.signal
import logging

logger = logging.getLogger(__name__)


class AudioPostProcessor:
    """
    Покращення якості синтезованого аудіо
    """
    
    def __init__(self, sample_rate: int = 48000):
        self.sample_rate = sample_rate
    
    def normalize_loudness(
        self,
        audio: np.ndarray,
        target_db: float = -20.0
    ) -> np.ndarray:
        """Нормалізувати гучність"""
        # Поточна гучність
        rms = np.sqrt(np.mean(audio**2))
        if rms == 0:
            return audio
        
        current_db = 20 * np.log10(rms)
        gain_db = target_db - current_db
        gain_linear = 10 ** (gain_db / 20)
        
        # Застосувати gain з clipping protection
        normalized = audio * gain_linear
        normalized = np.clip(normalized, -1.0, 1.0)
        
        return normalized.astype(np.float32)
    
    def remove_silence_edges(
        self,
        audio: np.ndarray,
        threshold: float = 0.005
    ) -> np.ndarray:
        """Видалити тишину на краях"""
        abs_audio = np.abs(audio)
        
        non_silent = np.where(abs_audio > threshold)[0]
        if len(non_silent) == 0:
            return audio
        
        start = non_silent[0]
        end = non_silent[-1] + 1
        
        return audio[start:end]
    
    def apply_fade(
        self,
        audio: np.ndarray,
        fade_duration_ms: float = 50
    ) -> np.ndarray:
        """Застосувати fade in/out для уникнення clicks"""
        fade_samples = int(fade_duration_ms * self.sample_rate / 1000)
        fade_samples = min(fade_samples, len(audio) // 2)
        
        # Fade in
        fade_in = np.linspace(0, 1, fade_samples)
        audio[:fade_samples] *= fade_in
        
        # Fade out
        fade_out = np.linspace(1, 0, fade_samples)
        audio[-fade_samples:] *= fade_out
        
        return audio
    
    def resample(
        self,
        audio: np.ndarray,
        target_sr: int
    ) -> np.ndarray:
        """Resample до іншої частоти"""
        if self.sample_rate == target_sr:
            return audio
        
        number_of_samples = int(
            len(audio) * target_sr / self.sample_rate
        )
        resampled = scipy.signal.resample(audio, number_of_samples)
        
        return resampled.astype(np.float32)
    
    def process_pipeline(
        self,
        audio: np.ndarray,
        target_sample_rate: Optional[int] = None,
        normalize: bool = True,
        fade: bool = True
    ) -> np.ndarray:
        """Повний post-processing"""
        # 1. Remove silence
        audio = self.remove_silence_edges(audio)
        
        # 2. Normalize
        if normalize:
            audio = self.normalize_loudness(audio)
        
        # 3. Fade
        if fade:
            audio = self.apply_fade(audio)
        
        # 4. Resample
        if target_sample_rate and target_sample_rate != self.sample_rate:
            audio = self.resample(audio, target_sample_rate)
        
        return audio
```

---

## 🔌 STT Service API

### REST Endpoints

```python
# stt-service/main.py
from fastapi import FastAPI, UploadFile, File, HTTPException, WebSocket
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import Optional
import numpy as np
import io
import wave
import logging
import time
from contextlib import asynccontextmanager

from stt.whisper_engine import WhisperEngine
from stt.audio_processor import AudioProcessor
from config import settings

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup/shutdown"""
    logger.info("Initializing STT service...")
    app.state.whisper = WhisperEngine(
        model_size=settings.WHISPER_MODEL,
        device=settings.DEVICE,
        compute_type=settings.COMPUTE_TYPE,
        language=settings.LANGUAGE
    )
    app.state.audio_processor = AudioProcessor(
        target_sample_rate=settings.SAMPLE_RATE
    )
    logger.info("STT service ready")
    yield


app = FastAPI(title="STT Service", lifespan=lifespan)


class TranscriptionResponse(BaseModel):
    text: str
    language: str
    language_probability: float
    duration: float
    processing_time: float
    confidence: float
    segments: list = []


@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "model": settings.WHISPER_MODEL,
        "device": settings.DEVICE
    }


@app.post("/api/transcribe", response_model=TranscriptionResponse)
async def transcribe(
    audio: UploadFile = File(...),
    language: Optional[str] = None,
    beam_size: int = 5
):
    """
    Transcribe uploaded audio file
    """
    try:
        # Read audio
        audio_bytes = await audio.read()
        audio_np, sample_rate = _decode_audio(audio_bytes)
        
        # Preprocess
        audio_np = app.state.audio_processor.process_pipeline(
            audio_np, sample_rate
        )
        
        # Transcribe
        result = app.state.whisper.transcribe(
            audio_np,
            language=language,
            beam_size=beam_size
        )
        
        return TranscriptionResponse(
            text=result.text,
            language=result.language,
            language_probability=result.language_probability,
            duration=result.duration,
            processing_time=result.processing_time,
            confidence=result.confidence,
            segments=result.segments
        )
        
    except Exception as e:
        logger.error(f"Transcription error: {e}", exc_info=True)
        raise HTTPException(500, str(e))


@app.websocket("/ws/transcribe")
async def websocket_transcribe(websocket: WebSocket):
    """
    WebSocket для streaming transcription
    """
    await websocket.accept()
    
    try:
        while True:
            # Receive audio chunk
            data = await websocket.receive_bytes()
            
            # Decode
            audio_np, sr = _decode_audio(data)
            audio_np = app.state.audio_processor.process_pipeline(
                audio_np, sr
            )
            
            # Transcribe
            result = app.state.whisper.transcribe(
                audio_np, vad_filter=True
            )
            
            # Send result
            await websocket.send_json({
                "text": result.text,
                "is_partial": False,
                "confidence": result.confidence
            })
            
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        await websocket.close()


def _decode_audio(audio_bytes: bytes):
    """Decode WAV/MP3 audio bytes to numpy"""
    # Спрощений варіант - тільки WAV
    with io.BytesIO(audio_bytes) as audio_file:
        with wave.open(audio_file, 'rb') as wf:
            sample_rate = wf.getframerate()
            n_frames = wf.getnframes()
            audio_data = wf.readframes(n_frames)
            
            # Convert to numpy
            if wf.getsampwidth() == 2:
                audio_np = np.frombuffer(audio_data, dtype=np.int16)
            elif wf.getsampwidth() == 4:
                audio_np = np.frombuffer(audio_data, dtype=np.int32)
            else:
                audio_np = np.frombuffer(audio_data, dtype=np.uint8)
    
    return audio_np, sample_rate


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8002)
```

---

## 🔌 TTS Service API

```python
# tts-service/main.py
from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse, Response
from pydantic import BaseModel
from typing import Optional
import numpy as np
import io
import wave
import logging
from contextlib import asynccontextmanager

from tts.silero_engine import SileroEngine
from tts.audio_postprocessor import AudioPostProcessor
from config import settings

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Initializing TTS service...")
    app.state.tts = SileroEngine(
        language=settings.LANGUAGE,
        speaker=settings.DEFAULT_SPEAKER,
        device=settings.DEVICE,
        sample_rate=settings.SAMPLE_RATE
    )
    app.state.postprocessor = AudioPostProcessor(
        sample_rate=settings.SAMPLE_RATE
    )
    logger.info("TTS service ready")
    yield


app = FastAPI(title="TTS Service", lifespan=lifespan)


class TTSRequest(BaseModel):
    text: str
    speaker: Optional[str] = None
    sample_rate: Optional[int] = None
    normalize: bool = True
    format: str = "wav"  # "wav", "mp3", "raw"


class TTSInfo(BaseModel):
    text_length: int
    duration: float
    sample_rate: int
    processing_time: float


@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "model": "silero-tts",
        "language": settings.LANGUAGE,
        "speakers": SileroEngine.UKRAINIAN_SPEAKERS
    }


@app.get("/api/voices")
async def list_voices():
    """Список доступних голосів"""
    return {
        "voices": [
            {
                "id": "mykyta",
                "name": "Микита",
                "gender": "male",
                "style": "professional",
                "language": "uk"
            },
            {
                "id": "oleksa",
                "name": "Олекса",
                "gender": "male",
                "style": "casual",
                "language": "uk"
            },
            {
                "id": "lada",
                "name": "Лада",
                "gender": "female",
                "style": "friendly",
                "language": "uk"
            },
            {
                "id": "dmytro",
                "name": "Дмитро",
                "gender": "male",
                "style": "authoritative",
                "language": "uk"
            }
        ]
    }


@app.post("/api/synthesize")
async def synthesize(request: TTSRequest):
    """
    Синтезувати мовлення, повернути аудіо
    """
    try:
        # Validate
        if not request.text.strip():
            raise HTTPException(400, "Text is empty")
        
        if len(request.text) > 5000:
            raise HTTPException(400, "Text too long (max 5000 chars)")
        
        # Synthesize
        result = app.state.tts.synthesize(
            text=request.text,
            speaker=request.speaker,
            sample_rate=request.sample_rate
        )
        
        # Post-process
        audio = app.state.postprocessor.process_pipeline(
            result.audio,
            target_sample_rate=request.sample_rate,
            normalize=request.normalize
        )
        
        # Convert to requested format
        if request.format == "wav":
            audio_bytes = _to_wav(audio, result.sample_rate)
            return Response(
                content=audio_bytes,
                media_type="audio/wav",
                headers={
                    "X-Duration": str(result.duration),
                    "X-Processing-Time": str(result.processing_time)
                }
            )
        elif request.format == "raw":
            return Response(
                content=audio.tobytes(),
                media_type="application/octet-stream"
            )
        else:
            raise HTTPException(400, f"Unsupported format: {request.format}")
            
    except Exception as e:
        logger.error(f"TTS error: {e}", exc_info=True)
        raise HTTPException(500, str(e))


@app.post("/api/synthesize/stream")
async def synthesize_streaming(request: TTSRequest):
    """
    Streaming synthesis (chunk by chunk)
    """
    async def generate():
        async for chunk in app.state.tts.synthesize_streaming(
            text=request.text,
            speaker=request.speaker
        ):
            yield chunk.tobytes()
    
    return StreamingResponse(
        generate(),
        media_type="application/octet-stream"
    )


def _to_wav(audio: np.ndarray, sample_rate: int) -> bytes:
    """Convert numpy array to WAV bytes"""
    # Normalize to int16
    audio_int16 = (audio * 32767).astype(np.int16)
    
    # Create WAV
    with io.BytesIO() as wav_file:
        with wave.open(wav_file, 'wb') as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(sample_rate)
            wf.writeframes(audio_int16.tobytes())
        
        return wav_file.getvalue()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8003)
```

---

## ⚡ Real-time Streaming

### WebRTC Audio Pipeline

```python
# backend/services/voice_pipeline.py
"""
Інтеграція STT/TTS з WebRTC аудіо потоками
"""
import asyncio
from collections import deque
import numpy as np
import logging
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class AudioChunk:
    data: np.ndarray
    timestamp: float
    sample_rate: int = 16000


class VoicePipeline:
    """
    Real-time voice pipeline: Audio → STT → LLM → TTS → Audio
    """
    
    def __init__(
        self,
        stt_service,
        llm_service,
        tts_service,
        sample_rate: int = 16000,
        chunk_duration_ms: int = 100,
        silence_threshold_ms: int = 500
    ):
        self.stt = stt_service
        self.llm = llm_service
        self.tts = tts_service
        
        self.sample_rate = sample_rate
        self.chunk_size = int(sample_rate * chunk_duration_ms / 1000)
        self.silence_threshold_samples = int(
            sample_rate * silence_threshold_ms / 1000
        )
        
        # Buffers
        self.audio_buffer = deque(maxlen=int(sample_rate * 30))  # 30 sec max
        self.is_speaking = False
        self.silence_count = 0
    
    async def process_audio_stream(
        self,
        audio_track
    ):
        """
        Обробити аудіо потік з WebRTC track
        """
        from av import AudioFrame
        
        speech_buffer = []
        
        try:
            while True:
                frame = await audio_track.recv()
                
                # Convert to numpy
                audio_data = frame.to_ndarray(format="s16").flatten()
                audio_float = audio_data.astype(np.float32) / 32768.0
                
                # VAD - simple energy-based
                energy = np.mean(audio_float ** 2)
                is_speech = energy > 0.001  # Threshold
                
                if is_speech:
                    speech_buffer.append(audio_data)
                    self.silence_count = 0
                    self.is_speaking = True
                else:
                    self.silence_count += len(audio_data)
                    
                    # Кінець мовлення?
                    if self.is_speaking and self.silence_count >= self.silence_threshold_samples:
                        if speech_buffer:
                            # Process complete utterance
                            full_audio = np.concatenate(speech_buffer)
                            await self._process_utterance(full_audio)
                            speech_buffer = []
                        self.is_speaking = False
                
        except Exception as e:
            logger.error(f"Voice pipeline error: {e}", exc_info=True)
    
    async def _process_utterance(self, audio: np.ndarray):
        """
        Обробити повне висловлювання
        """
        # 1. STT
        transcription = await self.stt.transcribe(
            audio=audio,
            language="uk"
        )
        
        if not transcription.text.strip():
            return
        
        logger.info(f"User said: {transcription.text}")
        
        # 2. LLM - generate response
        response_text = await self.llm.chat(
            messages=[{"role": "user", "content": transcription.text}],
            agent_name="orchestrator"
        )
        
        logger.info(f"Agent response: {response_text}")
        
        # 3. TTS
        tts_result = await self.tts.synthesize(
            text=response_text,
            speaker="mykyta"
        )
        
        # 4. Return audio (to be sent via WebRTC)
        # TODO: Send to output audio track
        return tts_result.audio
```

### VAD Integration

```python
# stt-service/stt/vad_processor.py
import torch
import numpy as np
import logging

logger = logging.getLogger(__name__)


class SileroVADProcessor:
    """
    Silero VAD для визначення початку/кінця мовлення
    """
    
    def __init__(self, threshold: float = 0.5, sample_rate: int = 16000):
        self.threshold = threshold
        self.sample_rate = sample_rate
        
        # Load model
        model, utils = torch.hub.load(
            repo_or_dir='snakers4/silero-vad',
            model='silero_vad',
            force_reload=False,
            onnx=True
        )
        
        self.model = model
        self.get_speech_timestamps = utils[0]
        self.VADIterator = utils[3]
        self.collect_chunks = utils[1]
        
        self.iterator = self.VADIterator(model)
    
    def detect_speech_timestamps(
        self,
        audio: np.ndarray,
        min_speech_duration_ms: int = 250,
        min_silence_duration_ms: int = 500
    ):
        """
        Визначити timestamps мовлення в аудіо
        """
        # Convert to torch
        if audio.dtype == np.int16:
            audio_torch = torch.from_numpy(audio.astype(np.float32) / 32768.0)
        else:
            audio_torch = torch.from_numpy(audio)
        
        # Get timestamps
        timestamps = self.get_speech_timestamps(
            audio_torch,
            self.model,
            sampling_rate=self.sample_rate,
            threshold=self.threshold,
            min_speech_duration_ms=min_speech_duration_ms,
            min_silence_duration_ms=min_silence_duration_ms
        )
        
        return timestamps
    
    def is_speech(self, audio_chunk: np.ndarray) -> bool:
        """Швидка перевірка чи є мовлення"""
        if audio_chunk.dtype == np.int16:
            audio_chunk = audio_chunk.astype(np.float32) / 32768.0
        
        speech_dict = self.iterator(
            audio_chunk,
            return_seconds=False
        )
        
        return speech_dict is not None and 'start' in speech_dict
    
    def reset(self):
        """Скинути стан"""
        self.iterator.reset_states()
```

---

## 🐳 Docker Setup

### STT Service Dockerfile

```dockerfile
# stt-service/Dockerfile
FROM nvidia/cuda:12.1.1-cudnn8-runtime-ubuntu22.04

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && apt-get install -y \
    python3.10 \
    python3-pip \
    ffmpeg \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip3 install --no-cache-dir -r requirements.txt

COPY . .

# Models will be downloaded on first run
RUN mkdir -p /app/models

EXPOSE 8002

CMD ["python3", "main.py"]
```

### TTS Service Dockerfile

```dockerfile
# tts-service/Dockerfile
FROM python:3.10-slim

WORKDIR /app

RUN apt-get update && apt-get install -y \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip3 install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8003

CMD ["python3", "main.py"]
```

### docker-compose snippet

```yaml
stt-service:
  build: ./stt-service
  container_name: stt-service
  runtime: nvidia
  environment:
    - NVIDIA_VISIBLE_DEVICES=all
    - WHISPER_MODEL=large-v3
    - DEVICE=cuda
    - COMPUTE_TYPE=float16
    - LANGUAGE=uk
    - SAMPLE_RATE=16000
  volumes:
    - ./stt-service/models:/app/models
  ports:
    - "8002:8002"
  networks:
    - agent-network
  deploy:
    resources:
      reservations:
        devices:
          - driver: nvidia
            count: 1
            capabilities: [gpu]

tts-service:
  build: ./tts-service
  container_name: tts-service
  environment:
    - LANGUAGE=uk
    - DEFAULT_SPEAKER=mykyta
    - DEVICE=cpu
    - SAMPLE_RATE=48000
  ports:
    - "8003:8003"
  networks:
    - agent-network
```

---

## ⚡ Performance Optimization

### STT Performance

| Оптимізація | Покращення |
|-------------|-----------|
| **large-v3 + GPU (float16)** | 1x (baseline) |
| **large-v3 + GPU (int8)** | ~1.5x faster |
| **medium + GPU** | ~2-3x faster |
| **VAD filter enabled** | -20% processing time |
| **Beam size 1** | ~1.3x faster (vs 5) |

```python
# Увімкнути int8 quantization
COMPUTE_TYPE=int8  # замість float16
```

### TTS Performance

```python
# Використати GPU для TTS (експериментально)
DEVICE=cuda  # замість cpu

# Або batch processing
async def synthesize_batch(texts: list):
    tasks = [tts.synthesize(text) for text in texts]
    return await asyncio.gather(*tasks)
```

### Latency Optimization

```python
# Pipeline: STT і TTS паралельно для наступного питання
async def parallel_pipeline(user_audio, previous_response_audio):
    # Поки грається previous_response_audio,
    # обробляємо наступне user_audio
    pass
```

---

## 🛡️ Fallback Options

### Web Speech API (Browser-based)

```javascript
// Frontend fallback якщо STT service недоступний
const recognition = new webkitSpeechRecognition() || new SpeechRecognition();
recognition.lang = 'uk-UA';
recognition.continuous = true;
recognition.interimResults = true;

recognition.onresult = (event) => {
    const transcript = event.results[event.results.length - 1][0].transcript;
    console.log('Transcript:', transcript);
};

recognition.start();
```

### Edge TTS (Microsoft, якщо Silero не працює)

```python
# Fallback через edge-tts
import edge_tts

async def synthesize_edge_tts(text: str, voice: str = "uk-UA-PolinaNeural"):
    communicate = edge_tts.Communicate(text, voice)
    
    audio_bytes = b""
    async for chunk in communicate.stream():
        if chunk["type"] == "audio":
            audio_bytes += chunk["data"]
    
    return audio_bytes
```

---

## 🧪 Тестування

### STT Test

```python
# stt-service/tests/test_stt.py
import pytest
import numpy as np
from stt.whisper_engine import WhisperEngine


def test_transcribe_ukrainian():
    engine = WhisperEngine(
        model_size="base",  # Use base for tests
        device="cpu",
        compute_type="int8"
    )
    
    # Load test audio
    audio = np.random.randn(16000 * 3).astype(np.float32) * 0.1
    
    result = engine.transcribe(audio, language="uk")
    
    assert result.language == "uk"
    assert result.text is not None
    assert result.processing_time > 0


def test_audio_processor():
    from stt.audio_processor import AudioProcessor
    
    processor = AudioProcessor(target_sample_rate=16000)
    
    # Test resampling
    audio_48k = np.random.randn(48000).astype(np.float32)
    audio_16k = processor.resample(audio_48k, 48000)
    
    assert len(audio_16k) == 16000
    assert audio_16k.dtype == np.float32
```

### TTS Test

```python
# tts-service/tests/test_tts.py
import pytest
from tts.silero_engine import SileroEngine


def test_synthesize_ukrainian():
    engine = SileroEngine(
        language="uk",
        speaker="mykyta",
        device="cpu"
    )
    
    result = engine.synthesize(
        text="Привіт! Як справи?",
        speaker="mykyta"
    )
    
    assert result.audio is not None
    assert len(result.audio) > 0
    assert result.duration > 0
    assert result.sample_rate == 48000
```

---

## 📊 Метрики

```python
from prometheus_client import Counter, Histogram

stt_requests = Counter('stt_requests_total', 'Total STT requests')
stt_duration = Histogram('stt_duration_seconds', 'STT processing time')
stt_audio_duration = Histogram('stt_audio_duration_seconds', 'Input audio duration')

tts_requests = Counter('tts_requests_total', 'Total TTS requests', ['speaker'])
tts_duration = Histogram('tts_duration_seconds', 'TTS processing time')
tts_rtf = Histogram('tts_real_time_factor', 'TTS real-time factor')
```

---

## 🔗 Інтеграція з Backend

```python
# backend/services/voice_service.py
import aiohttp
from typing import Optional


class VoiceService:
    def __init__(
        self,
        stt_url: str = "http://stt-service:8002",
        tts_url: str = "http://tts-service:8003"
    ):
        self.stt_url = stt_url
        self.tts_url = tts_url
    
    async def transcribe(self, audio_bytes: bytes) -> str:
        """STT: Audio -> Text"""
        async with aiohttp.ClientSession() as session:
            data = aiohttp.FormData()
            data.add_field('audio', audio_bytes, filename='audio.wav')
            
            async with session.post(
                f"{self.stt_url}/api/transcribe",
                data=data
            ) as resp:
                result = await resp.json()
                return result["text"]
    
    async def synthesize(self, text: str, speaker: str = "mykyta") -> bytes:
        """TTS: Text -> Audio"""
        async with aiohttp.ClientSession() as session:
            payload = {"text": text, "speaker": speaker}
            
            async with session.post(
                f"{self.tts_url}/api/synthesize",
                json=payload
            ) as resp:
                return await resp.read()
```

---

## 📋 TODO

- [ ] Streaming STT з partial results
- [ ] Voice cloning (XTTS v2)
- [ ] Emotion control в TTS
- [ ] Noise cancellation
- [ ] Echo cancellation (для WebRTC)
- [ ] Multi-language support
- [ ] A/B testing різних моделей

---

**Версія**: 1.0  
**Статус**: ✅ Готово до реалізації

## Матриця голосів — зафіксовано (P5-S1, 2026-09)

### STT
- Faster-Whisper `large-v3`, CPU int8. На GPU не переносити: RTX 2080 Ti (11 GB)
  зайнята LLM (~9.1 GB), для STT (~3 GB) місця немає. Перевірено спробою, відкочено.

### TTS за замовчуванням
| ID | Ім'я (frontend) | Рушій | Стать/мова |
|---|---|---|---|
| `uk_ua_001` (default) | Оксана | Piper Lada → fallback Silero mykyta | жіноча / українська |
| `uk_ua_002` | Богдан | Silero mykyta | чоловічий / українська |

- `baya` — НЕ для української (тільки en/ru). Silero v4_uk вміє лише `mykyta` українською.
- QA: обидва голоси синтезують UA-текст (lada ~3.9с, mykyta ~4.5с за ~2с аудіо);
  повторні запити йдуть з кешу (TTL 24г).
- Зміна дефолта: `tts-service/core/config.py::DEFAULT_SPEAKER` +
  `frontend/lib/store/settings.ts::ttsVoice` — обидва мають збігатися.

## Латентність голосового циклу — заміряно (P5-S2, 2026-09)

Холодний цикл, репліка ~3с (TTS Piper Lada -> STT large-v3 CPU -> WS chat -> TTS):

| Етап | Час | Нотатка |
|---|---|---|
| STT (large-v3, int8, CPU) | ~8.7с (RTF 2.8) | було 19.8с при ліміті 2 CPU; піднято до 6 CPU |
| Chat WS (routing + LLM stream) | ~4.7с | fast-path 0.0с, LLM ~0.5с, стрім токенів |
| TTS перше аудіо | ~1.2–1.6с | повтори — з кешу |
| **Разом** | **~15с** | бюджет 2с з README недосяжний на цьому залізі |

Чесний бюджет: перший токен відповіді ~12–14с, повний голосовий цикл ~15–16с.
Авто-відправка: frontend `useStreamingMic` (silence 1500мс + `vad_filter` + STT WS
`/v1/ws`) — працює, помилок STT в логах немає. Beam 5 лишаємо (якість UA важливіша
за ~30% виграшу greedy-декодування на шумному мікрофоні).
