# Специфікація: LivePortrait Avatar Service

## 📋 Зміст

1. [Огляд](#огляд)
2. [Архітектура](#архітектура)
3. [LivePortrait - Встановлення](#liveportrait---встановлення)
4. [WebRTC Streaming](#webrtc-streaming)
5. [Avatar Service API](#avatar-service-api)
6. [Оптимізація продуктивності](#оптимізація-продуктивності)
7. [Fallback рішення](#fallback-рішення)
8. [Код реалізації](#код-реалізації)

---

## 🎯 Огляд

**LivePortrait** - open-source бібліотека для генерації talking head відео з одного фото в реальному часі. Apache 2.0 license.

### Можливості
- ✅ Real-time rendering (25-30 FPS)
- ✅ Працює з одним reference image
- ✅ Motion controllable через keypoints
- ✅ Високоякісний lip-sync
- ✅ Підтримує expressions editing
- ✅ CUDA accelerated (NVIDIA GPU)

### Системні вимоги
- **GPU**: NVIDIA з CUDA, мінімум 4GB VRAM
- **Python**: 3.10+
- **PyTorch**: 2.0+ з CUDA
- **RAM**: 4GB+
- **ffmpeg-n4.4**

### Моделі (займають ~1.3GB)

| Model File | Size | Purpose |
|------------|------|---------|
| appearance_feature_extractor.safetensors | 300MB | Витягує features з фото |
| motion_extractor.safetensors | 300MB | Витягує motion keypoints |
| warping_module.safetensors | 300MB | Warps reference до target |
| spade_generator.safetensors | 300MB | Генерує final frame |
| stitching_retargeting_module.safetensors | 100MB | Stitching/retargeting |
| landmark.onnx | 50MB | Face landmark detection |

---

## 🏗️ Архітектура

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                      AVATAR SERVICE (Port 8001)                               │
│                        FastAPI + aiortc + LivePortrait                        │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  ┌──────────────────────────────────────────────────────────────────────┐   │
│  │                       WebRTC SERVER                                   │   │
│  │  ┌────────────┐  ┌────────────┐  ┌────────────┐  ┌─────────────┐    │   │
│  │  │  Signaling │  │  Peer      │  │  Media     │  │  TURN/STUN  │    │   │
│  │  │  (WS)      │  │  Connection│  │  Streams   │  │  (optional) │    │   │
│  │  └────────────┘  └────────────┘  └────────────┘  └─────────────┘    │   │
│  └──────────────────────────────────────────────────────────────────────┘   │
│                                    │                                          │
│  ┌─────────────────────────────────▼────────────────────────────────────┐   │
│  │                    PROCESSING PIPELINE                                 │   │
│  │                                                                        │   │
│  │   ┌────────────┐   ┌────────────┐   ┌────────────┐   ┌────────────┐   │   │
│  │   │   Audio    │──►│   Audio    │──►│   Audio    │──►│  VAD       │   │   │
│  │   │   Input    │   │   Decode   │   │   Features │   │  (Silero)  │   │   │
│  │   └────────────┘   └────────────┘   └────────────┘   └──────┬─────┘   │   │
│  │                                                              │         │   │
│  │                                                              ▼         │   │
│  │   ┌────────────┐   ┌────────────┐   ┌────────────┐   ┌────────────┐   │   │
│  │   │  Video     │◄──│  SPADE     │◄──│  Warping   │◄──│  Motion    │   │   │
│  │   │  Output    │   │  Generator │   │  Module    │   │  Extraction│   │   │
│  │   └────────────┘   └────────────┘   └────────────┘   └────────────┘   │   │
│  │        │                                                              │   │
│  │        ▼                                                              │   │
│  │   ┌────────────┐                                                     │   │
│  │   │  Video     │                                                     │   │
│  │   │  Encode    │                                                     │   │
│  │   │  (H.264)   │                                                     │   │
│  │   └────────────┘                                                     │   │
│  │        │                                                              │   │
│  │        ▼                                                              │   │
│  │   WebRTC Video Track                                                  │   │
│  └──────────────────────────────────────────────────────────────────────┘   │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 📦 LivePortrait - Встановлення

### Крок 1: Клонування

```bash
# В середині avatar-service/
git clone https://github.com/KwaiVGI/LivePortrait.git
cd LivePortrait
```

### Крок 2: Встановлення залежностей

```bash
# Створити conda environment
conda create -n liveportrait python=3.10 -y
conda activate liveportrait

# Встановити PyTorch з CUDA
pip install torch==2.3.0 torchvision==0.18.0 torchaudio==2.3.0 \
    --index-url https://download.pytorch.org/whl/cu118

# Встановити інші залежності
pip install -r requirements.txt
```

### requirements.txt

```text
torch>=2.0.0
torchvision>=0.15.0
torchaudio>=2.0.0
numpy<2.0
opencv-python>=4.7.0
scipy>=1.10.0
scikit-image>=0.20.0
mediapipe>=0.10.0
insightface>=0.7.0
onnxruntime>=1.15.0
ffmpeg-python>=0.2.0
pillow>=9.0.0
gradio>=4.0.0
fastapi>=0.110.0
uvicorn[standard]>=0.27.0
aiortc>=1.6.0
aiohttp>=3.9.0
python-multipart>=0.0.9
pydantic>=2.0.0
```

### Крок 3: Завантаження моделей

```bash
# Створити скрипт scripts/download_models.sh
#!/bin/bash
set -e

MODELS_DIR="./assets/models"
mkdir -p $MODELS_DIR

echo "Downloading LivePortrait models..."

# Appearance feature extractor
wget -O $MODELS_DIR/appearance_feature_extractor.safetensors \
    "https://huggingface.co/Kijai/LivePortrait_safetensors/resolve/main/appearance_feature_extractor.safetensors"

# Motion extractor
wget -O $MODELS_DIR/motion_extractor.safetensors \
    "https://huggingface.co/Kijai/LivePortrait_safetensors/resolve/main/motion_extractor.safetensors"

# Warping module
wget -O $MODELS_DIR/warping_module.safetensors \
    "https://huggingface.co/Kijai/LivePortrait_safetensors/resolve/main/warping_module.safetensors"

# SPADE generator
wget -O $MODELS_DIR/spade_generator.safetensors \
    "https://huggingface.co/Kijai/LivePortrait_safetensors/resolve/main/spade_generator.safetensors"

# Stitching/retargeting
wget -O $MODELS_DIR/stitching_retargeting_module.safetensors \
    "https://huggingface.co/Kijai/LivePortrait_safetensors/resolve/main/stitching_retargeting_module.safetensors"

# Landmark model
wget -O $MODELS_DIR/landmark.onnx \
    "https://huggingface.co/facefusion/models/resolve/main/2dfan4.onnx"

echo "Models downloaded successfully!"
ls -lh $MODELS_DIR/
```

### Структура проекту Avatar Service

```
avatar-service/
├── Dockerfile
├── requirements.txt
├── main.py                       # FastAPI entry point
├── config.py                     # Configuration
├── avatar/
│   ├── __init__.py
│   ├── liveportrait_engine.py   # Core LivePortrait wrapper
│   ├── reference_image.py        # Reference image handling
│   ├── audio_processor.py        # Audio feature extraction
│   └── video_stream.py           # Video encoding
├── webrtc/
│   ├── __init__.py
│   ├── peer_connection.py        # WebRTC peer logic
│   ├── signaling.py               # WebSocket signaling
│   └── media_streams.py           # Audio/video tracks
├── vad/
│   ├── __init__.py
│   └── silero_vad.py             # Voice activity detection
├── models/                        # LivePortrait models
│   ├── appearance_feature_extractor.safetensors
│   ├── motion_extractor.safetensors
│   ├── warping_module.safetensors
│   ├── spade_generator.safetensors
│   ├── stitching_retargeting_module.safetensors
│   └── landmark.onnx
├── assets/
│   └── avatar.jpg                 # Reference avatar image
├── scripts/
│   ├── download_models.sh
│   └── test_avatar.py
└── tests/
    └── test_avatar_service.py
```

---

## 📡 WebRTC Streaming

### Чому WebRTC?

| Перевага | Опис |
|----------|------|
| **Ultra-low latency** | < 500ms P2P streaming |
| **Built-in в браузерах** | Native підтримка |
| **Adaptive** | Автоматично адаптується до bandwidth |
| **Secure** | DTLS-SRTP encryption |

### Архітектура WebRTC

```
┌──────────────┐                                       ┌──────────────┐
│   Browser    │                                       │  Avatar      │
│              │   1. Offer (audio/video capabilities)  │  Service     │
│              │───────────────────────────────────────►│              │
│              │                                        │              │
│              │   2. Answer (accepted capabilities)    │              │
│              │◄───────────────────────────────────────│              │
│              │                                        │              │
│              │   3. ICE Candidates (NAT traversal)    │              │
│              │◄──────────────────────────────────────►│              │
│              │                                        │              │
│              │   4. DTLS Handshake (encryption)       │              │
│              │◄──────────────────────────────────────►│              │
│              │                                        │              │
│              │   5. Media Streaming (encrypted)       │              │
│              │═══════════════════════════════════════►│              │
│              │   Audio: User voice → STT              │              │
│              │   Video: Avatar → Display              │              │
│              │◄═══════════════════════════════════════│              │
└──────────────┘                                       └──────────────┘
```

### Signaling Protocol (WebSocket)

```json
// Client → Server: Join
{
  "type": "join",
  "sessionId": "uuid",
  "userId": "user-123"
}

// Server → Client: Ready
{
  "type": "ready",
  "sessionId": "uuid"
}

// Client → Server: Offer
{
  "type": "offer",
  "sdp": "v=0\r\no=- ..."
}

// Server → Client: Answer
{
  "type": "answer",
  "sdp": "v=0\r\no=- ..."
}

// Client → Server: ICE Candidate
{
  "type": "ice-candidate",
  "candidate": {
    "candidate": "candidate:...",
    "sdpMid": "0",
    "sdpMLineIndex": 0
  }
}

// Server → Client: ICE Candidate
{
  "type": "ice-candidate",
  "candidate": {...}
}
```

---

## 🔌 Avatar Service API

### REST Endpoints

#### 1. Health Check
```http
GET /health
Response 200:
{
  "status": "healthy",
  "gpu": "NVIDIA RTX 4080",
  "models_loaded": true,
  "active_sessions": 3
}
```

#### 2. Create Session
```http
POST /api/sessions
Body:
{
  "userId": "user-123",
  "sessionType": "consultation"
}
Response 201:
{
  "sessionId": "uuid",
  "websocketUrl": "ws://avatar:8001/ws/sessions/uuid",
  "iceServers": [...]
}
```

#### 3. Get Avatar Info
```http
GET /api/avatar
Response 200:
{
  "name": "Олена Петренко",
  "role": "Консультант приймальної комісії",
  "imageUrl": "/static/avatar.jpg",
  "available": true
}
```

#### 4. Update Reference Image
```http
POST /api/avatar/image
Body: multipart/form-data with image file
Response 200:
{
  "imageId": "uuid",
  "url": "/static/avatar-v2.jpg"
}
```

### WebSocket Endpoint

```http
WS /ws/sessions/{sessionId}
```

---

## 💻 Код Реалізації

### main.py - FastAPI Entry Point

```python
# avatar-service/main.py
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import logging

from avatar.liveportrait_engine import LivePortraitEngine
from webrtc.signaling import SignalingServer
from config import settings

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown"""
    logger.info("Starting Avatar Service...")
    
    # Initialize LivePortrait engine
    app.state.lp_engine = LivePortraitEngine(
        models_dir=settings.MODELS_DIR,
        reference_image=settings.AVATAR_IMAGE_PATH,
        device="cuda"
    )
    
    # Initialize signaling server
    app.state.signaling = SignalingServer()
    
    logger.info("Avatar Service ready")
    yield
    
    logger.info("Shutting down Avatar Service...")
    await app.state.signaling.close_all()


app = FastAPI(
    title="Avatar Service",
    description="LivePortrait-based real-time avatar",
    version="1.0.0",
    lifespan=lifespan
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "models_loaded": app.state.lp_engine.is_ready(),
        "active_sessions": app.state.signaling.active_count()
    }


@app.websocket("/ws/sessions/{session_id}")
async def websocket_endpoint(websocket: WebSocket, session_id: str):
    """
    WebSocket endpoint for WebRTC signaling
    """
    await websocket.accept()
    
    session = await app.state.signaling.create_session(
        session_id=session_id,
        websocket=websocket,
        lp_engine=app.state.lp_engine
    )
    
    try:
        await session.run()
    except WebSocketDisconnect:
        logger.info(f"Session {session_id} disconnected")
    finally:
        await app.state.signaling.close_session(session_id)
```

### config.py

```python
# avatar-service/config.py
from pydantic_settings import BaseSettings
from pathlib import Path


class Settings(BaseSettings):
    # Service
    SERVICE_NAME: str = "avatar-service"
    SERVICE_PORT: int = 8001
    
    # LivePortrait
    MODELS_DIR: str = "./models"
    AVATAR_IMAGE_PATH: str = "./assets/avatar.jpg"
    DEVICE: str = "cuda"  # або "cpu"
    
    # Video output
    OUTPUT_WIDTH: int = 512
    OUTPUT_HEIGHT: int = 512
    OUTPUT_FPS: int = 25
    VIDEO_CODEC: str = "h264"
    VIDEO_BITRATE: int = 2_000_000  # 2 Mbps
    
    # Audio
    AUDIO_SAMPLE_RATE: int = 16000
    AUDIO_CHANNELS: int = 1
    AUDIO_CHUNK_SIZE: int = 1024
    
    # VAD
    VAD_THRESHOLD: float = 0.5
    VAD_MIN_SILENCE_MS: int = 300
    
    # WebRTC
    ICE_SERVERS: list = [
        {"urls": "stun:stun.l.google.com:19302"},
        # {"urls": "turn:turn.example.com:3478", "username": "...", "credential": "..."}
    ]
    
    # Performance
    BATCH_SIZE: int = 1
    USE_HALF_PRECISION: bool = True
    ENABLE_TENSORRT: bool = False
    
    class Config:
        env_file = ".env"


settings = Settings()
```

### liveportrait_engine.py - Core Engine

```python
# avatar-service/avatar/liveportrait_engine.py
import torch
import numpy as np
import cv2
from pathlib import Path
from typing import Optional
import logging
import time

logger = logging.getLogger(__name__)


class LivePortraitEngine:
    """
    Wrapper над LivePortrait для real-time avatar generation
    """
    
    def __init__(
        self,
        models_dir: str,
        reference_image: str,
        device: str = "cuda"
    ):
        self.models_dir = Path(models_dir)
        self.reference_image_path = Path(reference_image)
        self.device = device
        
        self.is_ready_flag = False
        
        # Initialize
        self._load_models()
        self._prepare_reference()
        
        self.is_ready_flag = True
        logger.info("LivePortrait engine initialized")
    
    def _load_models(self):
        """Завантажити всі моделі LivePortrait"""
        logger.info("Loading LivePortrait models...")
        
        # Appearance feature extractor
        self.appearance_extractor = self._load_model(
            "appearance_feature_extractor.safetensors"
        )
        
        # Motion extractor
        self.motion_extractor = self._load_model(
            "motion_extractor.safetensors"
        )
        
        # Warping module
        self.warping_module = self._load_model(
            "warping_module.safetensors"
        )
        
        # SPADE generator
        self.spade_generator = self._load_model(
            "spade_generator.safetensors"
        )
        
        # Stitching module
        self.stitching_module = self._load_model(
            "stitching_retargeting_module.safetensors"
        )
        
        # Move to GPU
        if self.device == "cuda":
            self.appearance_extractor = self.appearance_extractor.cuda()
            self.motion_extractor = self.motion_extractor.cuda()
            self.warping_module = self.warping_module.cuda()
            self.spade_generator = self.spade_generator.cuda()
            self.stitching_module = self.stitching_module.cuda()
            
            # Half precision для швидкості
            if self.config.USE_HALF_PRECISION:
                self.appearance_extractor = self.appearance_extractor.half()
                self.motion_extractor = self.motion_extractor.half()
                self.warping_module = self.warping_module.half()
                self.spade_generator = self.spade_generator.half()
        
        # Set to eval mode
        self.appearance_extractor.eval()
        self.motion_extractor.eval()
        self.warping_module.eval()
        self.spade_generator.eval()
        self.stitching_module.eval()
        
        logger.info("All models loaded successfully")
    
    def _load_model(self, filename: str):
        """Завантажити одну модель"""
        model_path = self.models_dir / filename
        
        if not model_path.exists():
            raise FileNotFoundError(
                f"Model not found: {model_path}\n"
                f"Run scripts/download_models.sh first"
            )
        
        # LivePortrait використовує власний формат
        from safetensors.torch import load_file
        
        # Load state dict
        state_dict = load_file(str(model_path))
        
        # Тут потрібно правильно ініціалізувати архітектуру моделі
        # Це залежить від конкретної версії LivePortrait
        # Для спрощення - імпортуємо з LivePortrait модуля
        from LivePortrait.modules.spade_generator import SPADEDecoder
        from LivePortrait.modules.warping_network import WarpingNetwork
        # ... імпорти інших модулів
        
        # TODO: правильна ініціалізація залежно від типу моделі
        return state_dict
    
    def _prepare_reference(self):
        """Підготувати reference image"""
        logger.info(f"Loading reference image: {self.reference_image_path}")
        
        if not self.reference_image_path.exists():
            raise FileNotFoundError(
                f"Reference image not found: {self.reference_image_path}\n"
                f"Place avatar photo at this path"
            )
        
        # Завантажити image
        img = cv2.imread(str(self.reference_image_path))
        img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        img = cv2.resize(img, (512, 512))
        
        # Витягнути features
        self.reference_image = img
        
        # Appearance features
        with torch.no_grad():
            img_tensor = self._to_tensor(img).unsqueeze(0)
            if self.device == "cuda":
                img_tensor = img_tensor.cuda()
                if self.config.USE_HALF_PRECISION:
                    img_tensor = img_tensor.half()
            
            # Extract appearance features
            self.appearance_features = self.appearance_extractor(img_tensor)
        
        # Витягнути reference keypoints
        self.reference_keypoints = self._extract_keypoints(img_tensor)
        
        logger.info("Reference image prepared")
    
    def _to_tensor(self, img: np.ndarray) -> torch.Tensor:
        """Convert numpy image to tensor"""
        # Normalize to [-1, 1]
        img = img.astype(np.float32) / 255.0
        img = (img - 0.5) / 0.5
        # HWC -> CHW
        img = img.transpose(2, 0, 1)
        return torch.from_numpy(img)
    
    def _extract_keypoints(self, img_tensor: torch.Tensor) -> dict:
        """Витягти keypoints з reference image"""
        with torch.no_grad():
            keypoints = self.motion_extractor(img_tensor)
        return keypoints
    
    def process_audio_chunk(
        self,
        audio_chunk: np.ndarray
    ) -> Optional[np.ndarray]:
        """
        Обробити audio chunk і повернути відео frame
        
        Args:
            audio_chunk: numpy array [samples], int16 or float32
        
        Returns:
            RGB image [H, W, 3], uint8
        """
        try:
            # 1. Audio features (для lip-sync)
            audio_features = self._extract_audio_features(audio_chunk)
            
            # 2. Витягнути motion з audio
            # В LivePortrait motion береться з driving video,
            # але ми адаптуємо для audio-driven
            
            # Спрощений варіант: використовуємо audio amplitude
            # для управління expression keypoints
            motion_keypoints = self._audio_to_motion(audio_features)
            
            # 3. Warp reference image
            with torch.no_grad():
                warped = self.warping_module(
                    self.appearance_features,
                    self.reference_keypoints,
                    motion_keypoints
                )
                
                # 4. Generate final frame
                frame = self.spade_generator(warped)
                
                # 5. Convert to numpy
                frame = frame.squeeze(0).cpu().float().numpy()
                frame = (frame + 1) / 2  # [-1, 1] -> [0, 1]
                frame = (frame * 255).clip(0, 255).astype(np.uint8)
                frame = frame.transpose(1, 2, 0)  # CHW -> HWC
            
            return frame
            
        except Exception as e:
            logger.error(f"Error processing audio: {e}", exc_info=True)
            return None
    
    def _extract_audio_features(self, audio: np.ndarray) -> np.ndarray:
        """
        Витягнути features з audio для lip-sync
        """
        # Нормалізація
        if audio.dtype == np.int16:
            audio = audio.astype(np.float32) / 32768.0
        
        # Простий варіант: MFCC або mel-spectrogram
        # Для production - використати wav2vec2 або hubert
        
        # FFT для частотного аналізу
        fft = np.fft.rfft(audio)
        magnitude = np.abs(fft)
        
        # Mel-scale approximation
        # Тут має бути справжній mel-spectrogram
        # Для prototype - спрощена версія
        
        return magnitude
    
    def _audio_to_motion(self, audio_features: np.ndarray) -> dict:
        """
        Конвертувати audio features в motion keypoints
        """
        # Спрощена версія: amplitude -> mouth opening
        amplitude = np.mean(np.abs(audio_features))
        
        # Оновити mouth keypoint
        # Це placeholder - в реальності потрібна нейронна мережа
        motion = self.reference_keypoints.copy()
        
        # Змінити expression для mouth
        if 'expression' in motion:
            motion['expression'][:, 14:18] *= (1 + amplitude * 2)
        
        return motion
    
    def is_ready(self) -> bool:
        return self.is_ready_flag
```

### peer_connection.py - WebRTC Logic

```python
# avatar-service/webrtc/peer_connection.py
from aiortc import (
    RTCPeerConnection,
    RTCSessionDescription,
    MediaStreamTrack,
    VideoStreamTrack
)
from aiortc.contrib.media import MediaBlackhole, MediaPlayer, MediaRecorder
from av import VideoFrame
import asyncio
import numpy as np
import logging
from typing import Optional

logger = logging.getLogger(__name__)


class AvatarVideoTrack(VideoStreamTrack):
    """
    Custom video track що генерує avatar frames
    """
    
    kind = "video"
    
    def __init__(self, lp_engine, audio_track=None):
        super().__init__()
        self.lp_engine = lp_engine
        self.audio_track = audio_track
        self._timestamp = 0
        self._time_base = 1 / 25  # 25 FPS
        self._current_frame = None
    
    async def recv(self):
        """
        Генерувати наступний video frame
        """
        # Отримати audio chunk якщо є
        audio_data = None
        if self.audio_track:
            try:
                audio_frame = await self.audio_track.recv()
                audio_data = audio_frame.to_ndarray()
            except Exception:
                pass
        
        # Генерувати frame
        if audio_data is not None:
            frame = self.lp_engine.process_audio_chunk(audio_data)
        else:
            frame = self._get_idle_frame()
        
        if frame is None:
            frame = self._get_idle_frame()
        
        # Конвертувати в VideoFrame
        video_frame = VideoFrame.from_ndarray(frame, format="rgb24")
        video_frame.pts = self._timestamp
        video_frame.time_base = self._time_base
        
        self._timestamp += int(self._time_base * 90000)  # 90kHz clock
        
        return video_frame
    
    def _get_idle_frame(self) -> np.ndarray:
        """Повернути idle frame (idle animation)"""
        if self._current_frame is not None:
            return self._current_frame
        
        # Static reference image
        return self.lp_engine.reference_image.copy()


class WebRTCSession:
    """
    Одна WebRTC сесія з клієнтом
    """
    
    def __init__(self, session_id: str, lp_engine):
        self.session_id = session_id
        self.lp_engine = lp_engine
        self.pc: Optional[RTCPeerConnection] = None
        self.audio_track = None
    
    async def handle_offer(self, offer_sdp: str) -> str:
        """
        Обробити offer від клієнта, повернути answer
        """
        # Create peer connection
        self.pc = RTCPeerConnection()
        
        # Add avatar video track
        avatar_track = AvatarVideoTrack(self.lp_engine, audio_track=None)
        self.pc.addTrack(avatar_track)
        
        # Handle incoming audio (user's voice)
        @self.pc.on("track")
        async def on_track(track):
            logger.info(f"Track received: {track.kind}")
            if track.kind == "audio":
                self.audio_track = track
                avatar_track.audio_track = track
                
                # Process audio in background
                asyncio.create_task(self._process_audio(track))
        
        # Set remote description
        await self.pc.setRemoteDescription(
            RTCSessionDescription(sdp=offer_sdp, type="offer")
        )
        
        # Create answer
        answer = await self.pc.createAnswer()
        await self.pc.setLocalDescription(answer)
        
        return self.pc.localDescription.sdp
    
    async def add_ice_candidate(self, candidate):
        """Додати ICE candidate"""
        if self.pc:
            await self.pc.addIceCandidate(candidate)
    
    async def _process_audio(self, audio_track):
        """
        Обробляти audio track (STT pipeline)
        """
        from vad.silero_vad import SileroVAD
        
        vad = SileroVAD()
        
        try:
            while True:
                frame = await audio_track.recv()
                audio = frame.to_ndarray()
                
                # VAD check
                is_speech = vad.is_speech(audio)
                
                if is_speech:
                    # TODO: Send to STT service
                    # For now, just log
                    logger.debug("Speech detected")
        except Exception as e:
            logger.info(f"Audio processing ended: {e}")
    
    async def close(self):
        """Закрити з'єднання"""
        if self.pc:
            await self.pc.close()
            logger.info(f"Session {self.session_id} closed")
```

### signaling.py - WebSocket Signaling

```python
# avatar-service/webrtc/signaling.py
from fastapi import WebSocket
from typing import Dict
import json
import logging
import asyncio

from .peer_connection import WebRTCSession

logger = logging.getLogger(__name__)


class SignalingServer:
    def __init__(self):
        self.sessions: Dict[str, WebRTCSession] = {}
        self.peer_to_session: Dict[WebSocket, str] = {}
    
    async def create_session(
        self,
        session_id: str,
        websocket: WebSocket,
        lp_engine
    ) -> WebRTCSession:
        session = WebRTCSession(
            session_id=session_id,
            lp_engine=lp_engine
        )
        
        self.sessions[session_id] = session
        self.peer_to_session[websocket] = session_id
        
        return session
    
    def active_count(self) -> int:
        return len(self.sessions)
    
    async def close_session(self, session_id: str):
        if session_id in self.sessions:
            await self.sessions[session_id].close()
            del self.sessions[session_id]
    
    async def close_all(self):
        for session in self.sessions.values():
            await session.close()
        self.sessions.clear()
```

### silero_vad.py - Voice Activity Detection

```python
# avatar-service/vad/silero_vad.py
import torch
import numpy as np
import logging

logger = logging.getLogger(__name__)


class SileroVAD:
    """
    Silero VAD для визначення активності мовлення
    """
    
    def __init__(self, threshold: float = 0.5):
        self.threshold = threshold
        
        # Завантажити модель
        model, utils = torch.hub.load(
            repo_or_dir='snakers4/silero-vad',
            model='silero_vad',
            force_reload=False,
            onnx=True
        )
        
        self.model = model
        self.get_speech_timestamps = utils[0]
        self.VADIterator = utils[3]
        
        self.iterator = self.VADIterator(model)
        
        logger.info("Silero VAD loaded")
    
    def is_speech(self, audio_chunk: np.ndarray) -> bool:
        """
        Перевірити чи є мовлення в audio chunk
        
        Args:
            audio_chunk: numpy array [samples], int16 or float32, 16kHz
        
        Returns:
            True якщо є мовлення
        """
        # Конвертувати в float32
        if audio_chunk.dtype == np.int16:
            audio_chunk = audio_chunk.astype(np.float32) / 32768.0
        
        # Reshape якщо потрібно
        if audio_chunk.ndim > 1:
            audio_chunk = audio_chunk.squeeze()
        
        # Перевірити через iterator
        try:
            speech_dict = self.iterator(audio_chunk, return_seconds=False)
            
            if speech_dict and 'start' in speech_dict:
                return True
            
            return False
        except Exception as e:
            logger.error(f"VAD error: {e}")
            return False
    
    def reset(self):
        """Скинути стан VAD"""
        self.iterator.reset_states()
```

---

## ⚡ Оптимізація Продуктивності

### 1. GPU Warmup

```python
# scripts/warmup.py
import torch
from avatar.liveportrait_engine import LivePortraitEngine

def warmup():
    """Прогріти GPU перед production"""
    engine = LivePortraitEngine(
        models_dir="./models",
        reference_image="./assets/avatar.jpg"
    )
    
    # Прогнати dummy inference
    dummy_audio = np.random.randn(16000).astype(np.float32)  # 1 sec
    
    for i in range(5):
        frame = engine.process_audio_chunk(dummy_audio)
        print(f"Warmup iteration {i+1}/5 done")
    
    print("GPU warmed up!")

if __name__ == "__main__":
    warmup()
```

### 2. Mixed Precision (FP16)

```python
# В config
USE_HALF_PRECISION = True  # ~2x швидше, мінімальна втрата якості
```

### 3. TensorRT Optimization

```python
# scripts/export_tensorrt.py
import torch
from torch2trt import torch2trt

# Після завантаження моделі
if settings.ENABLE_TENSORRT:
    # Створити dummy input
    dummy_input = torch.randn(1, 3, 512, 512).cuda().half()
    
    # Конвертувати
    self.spade_generator_trt = torch2trt(
        self.spade_generator,
        [dummy_input],
        fp16_mode=True
    )
```

### 4. Async Pipeline

```python
import asyncio
from collections import deque

class AsyncAvatarPipeline:
    def __init__(self, engine):
        self.engine = engine
        self.audio_queue = asyncio.Queue(maxsize=10)
        self.frame_queue = asyncio.Queue(maxsize=3)
        self.running = False
    
    async def start(self):
        self.running = True
        # Producer: receive audio
        asyncio.create_task(self._audio_producer())
        # Consumer: generate frames
        asyncio.create_task(self._frame_consumer())
    
    async def _audio_producer(self):
        # Receives audio from WebRTC track
        pass
    
    async def _frame_consumer(self):
        while self.running:
            audio_chunk = await self.audio_queue.get()
            frame = self.engine.process_audio_chunk(audio_chunk)
            if frame is not None:
                await self.frame_queue.put(frame)
    
    async def get_frame(self):
        return await self.frame_queue.get()
```

### 5. Profile Performance

```python
import time
import logging

logger = logging.getLogger(__name__)


class PerformanceMonitor:
    def __init__(self):
        self.frame_times = deque(maxlen=100)
        self.fps_counter = 0
        self.last_report = time.time()
    
    def record_frame(self, duration_ms: float):
        self.frame_times.append(duration_ms)
        self.fps_counter += 1
        
        if time.time() - self.last_report > 5:
            avg = sum(self.frame_times) / len(self.frame_times)
            fps = self.fps_counter / (time.time() - self.last_report)
            logger.info(
                f"[Avatar] Avg frame: {avg:.1f}ms | FPS: {fps:.1f}"
            )
            self.fps_counter = 0
            self.last_report = time.time()
```

---

## 🛡️ Fallback Рішення

### Live2D Fallback (Low GPU / No GPU)

```python
# avatar-service/fallback/live2d_renderer.py
"""
Якщо LivePortrait не може працювати (немає GPU),
використовуємо Live2D анімацію в браузері.
"""

LIVE2D_CONFIG = {
    "model": "Hiyori",
    "motions": {
        "idle": "Idle",
        "talking": "Talking",
        "happy": "Happy"
    },
    "expressions": {
        "neutral": 0,
        "happy": 1,
        "sad": 2,
        "surprised": 3
    }
}
```

### Static Image + Animations Fallback

```javascript
// Frontend fallback
function animateStaticAvatar(text) {
    const avatar = document.getElementById('avatar');
    
    // Mouth animation based on text
    const words = text.split(' ');
    let i = 0;
    
    const interval = setInterval(() => {
        if (i >= words.length) {
            clearInterval(interval);
            avatar.src = '/static/avatar-mouth-closed.png';
            return;
        }
        
        // Alternate between open/closed mouth
        const mouthState = i % 2 === 0 ? 'open' : 'closed';
        avatar.src = `/static/avatar-mouth-${mouthState}.png`;
        i++;
    }, 100);
}
```

---

## 🐳 Docker Setup

### Dockerfile

```dockerfile
# avatar-service/Dockerfile
FROM nvidia/cuda:12.1.1-cudnn8-runtime-ubuntu22.04

ENV DEBIAN_FRONTEND=noninteractive
ENV PYTHONUNBUFFERED=1

# System dependencies
RUN apt-get update && apt-get install -y \
    python3.10 \
    python3-pip \
    python3.10-venv \
    ffmpeg \
    libgl1-mesa-glx \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender-dev \
    libgomp1 \
    git \
    wget \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Python dependencies
COPY requirements.txt .
RUN pip3 install --no-cache-dir -r requirements.txt

# Copy code
COPY . .

# Models will be downloaded by entrypoint
# Or mounted as volume

EXPOSE 8001

CMD ["python3", "main.py"]
```

### docker-compose snippet

```yaml
avatar-service:
  build: ./avatar-service
  container_name: avatar-service
  runtime: nvidia  # NVIDIA Container Runtime
  environment:
    - NVIDIA_VISIBLE_DEVICES=all
    - CUDA_VISIBLE_DEVICES=0
    - MODELS_DIR=/app/models
    - AVATAR_IMAGE_PATH=/app/assets/avatar.jpg
  volumes:
    - ./avatar-service/models:/app/models
    - ./avatar-service/assets:/app/assets
  ports:
    - "8001:8001"
  networks:
    - agent-network
  deploy:
    resources:
      reservations:
        devices:
          - driver: nvidia
            count: 1
            capabilities: [gpu]
```

---

## 🧪 Тестування

### Manual Test

```bash
# Запустити сервіс
cd avatar-service
python main.py

# В іншому терміналі
python scripts/test_avatar.py
```

### test_avatar.py

```python
# avatar-service/scripts/test_avatar.py
import asyncio
import numpy as np
from avatar.liveportrait_engine import LivePortraitEngine


async def test_basic_inference():
    """Тест базового inference"""
    print("Loading engine...")
    engine = LivePortraitEngine(
        models_dir="./models",
        reference_image="./assets/avatar.jpg"
    )
    
    print("Processing audio chunks...")
    
    # Симулювати 3 секунди audio
    for i in range(75):  # 25 FPS * 3 sec
        # 1 second = 16000 samples, /25 = 640 samples per chunk
        audio = np.random.randn(640).astype(np.float32) * 0.1
        
        frame = engine.process_audio_chunk(audio)
        
        if frame is not None:
            print(f"Frame {i}: shape={frame.shape}, dtype={frame.dtype}")
        else:
            print(f"Frame {i}: FAILED")
        
        await asyncio.sleep(0.04)  # 25 FPS


if __name__ == "__main__":
    asyncio.run(test_basic_inference())
```

---

## 📊 Метрики та Логування

### Prometheus Metrics

```python
from prometheus_client import Counter, Histogram, Gauge

avatar_fps = Gauge('avatar_fps', 'Current FPS')
avatar_latency = Histogram(
    'avatar_frame_latency_ms',
    'Frame generation latency in milliseconds'
)
avatar_sessions = Gauge(
    'avatar_active_sessions',
    'Number of active avatar sessions'
)
avatar_errors = Counter(
    'avatar_errors_total',
    'Total avatar generation errors'
)

# Використання
with avatar_latency.time():
    frame = engine.process_audio_chunk(audio)

avatar_fps.set(current_fps)
avatar_sessions.set(len(sessions))
```

---

## 🔗 Інтеграція з Backend

Backend викликає Avatar Service через WebSocket для WebRTC signaling.

```python
# backend/services/avatar_service.py
import aiohttp
import json


class AvatarServiceClient:
    def __init__(self, avatar_url: str = "http://avatar-service:8001"):
        self.avatar_url = avatar_url
    
    async def health_check(self) -> bool:
        async with aiohttp.ClientSession() as session:
            async with session.get(f"{self.avatar_url}/health") as resp:
                data = await resp.json()
                return data.get("status") == "healthy"
    
    async def get_avatar_info(self) -> dict:
        async with aiohttp.ClientSession() as session:
            async with session.get(f"{self.avatar_url}/api/avatar") as resp:
                return await resp.json()
```

---

## 📋 TODO / Подальші Покращення

- [ ] Audio-driven lip-sync (використати wav2vec2 замість amplitude)
- [ ] Multi-person support (кілька аватарів)
- [ ] Background replacement
- [ ] Emotion control
- [ ] Higher resolution (1024x1024)
- [ ] TensorRT optimization
- [ ] ONNX export для швидшого inference
- [ ] Streaming з H.265 замість H.264

---

**Версія**: 1.0  
**Статус**: ✅ Готово до реалізації
