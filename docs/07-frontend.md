# Специфікація: Frontend (Next.js)

## 📋 Зміст

1. [Огляд](#огляд)
2. [Архітектура Frontend](#архітектура-frontend)
3. [Технологічний Стек](#технологічний-стек)
4. [Структура проекту](#структура-проекту)
5. [UI/UX Дизайн](#uiux-дизайн)
6. [WebRTC Client](#webrtc-client)
7. [Voice Input/Output](#voice-inputoutput)
8. [Chat Interface](#chat-interface)
9. [WebSocket Integration](#websocket-integration)
10. [State Management](#state-management)
11. [Компоненти](#компоненти)
12. [Код реалізації](#код-реалізації)

---

## 🎯 Огляд

Frontend - це веб-додаток для взаємодії абітурієнтів з AI-аватаром. Забезпечує:
- Real-time avatar streaming (WebRTC)
- Voice input (Web Speech API / streaming)
- Text chat (fallback)
- Conversation history
- Settings (мова, голос, тощо)

### Вимоги до UX

| Вимога | Опис |
|--------|------|
| **Latency** | < 100ms для UI interactions |
| **Responsive** | Працює на desktop, tablet, mobile |
| **Accessible** | WCAG 2.1 AA compliance |
| **UA Language** | Українська (за замовчуванням) |
| **Modern browsers** | Chrome 90+, Firefox 88+, Safari 14+ |

---

## 🏗️ Архітектура Frontend

### Component Architecture

```
┌──────────────────────────────────────────────────────────────────┐
│                      Frontend Architecture                         │
├──────────────────────────────────────────────────────────────────┤
│                                                                   │
│  ┌────────────────────────────────────────────────────────────┐  │
│  │                       Pages (App Router)                     │  │
│  │  /                  /chat             /settings             │  │
│  └────────────────────────────────────────────────────────────┘  │
│                                │                                  │
│  ┌─────────────────────────────▼─────────────────────────────┐  │
│  │                      Layout Components                       │  │
│  │  Header, Sidebar, Footer, ErrorBoundary                     │  │
│  └─────────────────────────────┬─────────────────────────────┘  │
│                                │                                  │
│  ┌─────────────────────────────▼─────────────────────────────┐  │
│  │                    Feature Components                        │  │
│  │  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐  │  │
│  │  │ Avatar   │  │ Chat     │  │ Voice    │  │ Settings │  │  │
│  │  │ Video    │  │ Input    │  │ Control  │  │ Panel    │  │  │
│  │  └──────────┘  └──────────┘  └──────────┘  └──────────┘  │  │
│  └─────────────────────────────┬─────────────────────────────┘  │
│                                │                                  │
│  ┌─────────────────────────────▼─────────────────────────────┐  │
│  │                    Custom Hooks                              │  │
│  │  useWebRTC, useWebSocket, useChat, useVoice, useAvatar     │  │
│  └─────────────────────────────┬─────────────────────────────┘  │
│                                │                                  │
│  ┌─────────────────────────────▼─────────────────────────────┐  │
│  │                     Services Layer                           │  │
│  │  API Client, WebSocket Client, WebRTC Manager               │  │
│  └─────────────────────────────┬─────────────────────────────┘  │
│                                │                                  │
│  ┌─────────────────────────────▼─────────────────────────────┐  │
│  │                    State Management (Zustand)                │  │
│  │  Session Store, Chat Store, Settings Store                   │  │
│  └────────────────────────────────────────────────────────────┘  │
│                                                                   │
└──────────────────────────────────────────────────────────────────┘
```

---

## 🛠️ Технологічний Стек

| Layer | Технологія | Версія | Призначення |
|-------|-----------|--------|-------------|
| **Framework** | Next.js | 14+ | React framework, App Router |
| **Language** | TypeScript | 5+ | Type safety |
| **UI Library** | React | 18+ | Components |
| **Styling** | Tailwind CSS | 3.4+ | Utility-first CSS |
| **UI Components** | shadcn/ui | Latest | Pre-built accessible components |
| **State** | Zustand | 4+ | Lightweight state management |
| **Forms** | React Hook Form | 7+ | Form handling |
| **Validation** | Zod | 3+ | Schema validation |
| **HTTP Client** | fetch / axios | - | API calls |
| **WebSocket** | native / socket.io-client | - | Real-time comms |
| **WebRTC** | native browser API | - | Audio/video streaming |
| **Icons** | Lucide React | Latest | Icons |
| **i18n** | next-intl | Latest | Internationalization |
| **Date** | date-fns | Latest | Date formatting |

---

## 📁 Структура проекту

```
frontend/
├── package.json
├── tsconfig.json
├── next.config.js
├── tailwind.config.ts
├── postcss.config.js
├── .env.local.example
├── public/
│   ├── avatar.jpg                    # Fallback avatar image
│   ├── favicon.ico
│   └── locales/
│       ├── uk/
│       │   └── common.json
│       └── en/
│           └── common.json
├── src/
│   ├── app/
│   │   ├── layout.tsx                # Root layout
│   │   ├── page.tsx                  # Home page
│   │   ├── globals.css
│   │   ├── chat/
│   │   │   └── page.tsx              # Main chat page
│   │   ├── settings/
│   │   │   └── page.tsx              # Settings
│   │   └── api/
│   │       └── ...
│   ├── components/
│   │   ├── ui/                       # shadcn/ui components
│   │   │   ├── button.tsx
│   │   │   ├── input.tsx
│   │   │   └── ...
│   │   ├── avatar/
│   │   │   ├── AvatarVideo.tsx       # WebRTC video player
│   │   │   ├── AvatarFallback.tsx    # Static fallback
│   │   │   └── AvatarControls.tsx
│   │   ├── chat/
│   │   │   ├── ChatInput.tsx         # Text input
│   │   │   ├── ChatMessages.tsx      # Message list
│   │   │   ├── ChatMessage.tsx       # Single message
│   │   │   └── ChatHeader.tsx
│   │   ├── voice/
│   │   │   ├── VoiceButton.tsx       # Mic button
│   │   │   ├── VoiceVisualizer.tsx   # Audio waveform
│   │   │   └── VoiceControls.tsx
│   │   ├── layout/
│   │   │   ├── Header.tsx
│   │   │   ├── Sidebar.tsx
│   │   │   └── Footer.tsx
│   │   └── common/
│   │       ├── Loading.tsx
│   │       ├── ErrorBoundary.tsx
│   │       └── ...
│   ├── hooks/
│   │   ├── useWebRTC.ts              # WebRTC management
│   │   ├── useWebSocket.ts           # WS connection
│   │   ├── useChat.ts                # Chat logic
│   │   ├── useVoice.ts               # Voice input/output
│   │   ├── useAvatar.ts              # Avatar control
│   │   ├── useSession.ts             # Session management
│   │   └── useAudioRecorder.ts       # Audio recording
│   ├── services/
│   │   ├── api.ts                    # REST API client
│   │   ├── websocket.ts              # WS client
│   │   ├── webrtc.ts                 # WebRTC manager
│   │   └── audio.ts                  # Audio utilities
│   ├── stores/
│   │   ├── session.ts                # Session state
│   │   ├── chat.ts                   # Chat state
│   │   ├── settings.ts               # Settings
│   │   └── avatar.ts                 # Avatar state
│   ├── lib/
│   │   ├── utils.ts
│   │   ├── constants.ts
│   │   └── types.ts
│   ├── types/
│   │   ├── api.ts
│   │   ├── chat.ts
│   │   ├── avatar.ts
│   │   └── websocket.ts
│   ├── i18n/
│   │   ├── config.ts
│   │   └── locales.ts
│   └── styles/
│       └── globals.css
└── tests/
    ├── unit/
    └── e2e/
```

---

## 🎨 UI/UX Дизайн

### Головна Сторінка (Chat)

```
┌─────────────────────────────────────────────────────────────────┐
│  [Logo] University AI Consultant              [⚙️ Settings] [ⓘ] │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  ┌──────────────────────────────────┐  ┌──────────────────────┐ │
│  │                                  │  │  Conversation        │ │
│  │                                  │  │                      │ │
│  │                                  │  │  ┌────────────────┐ │ │
│  │      [Avatar Video Stream]       │  │  │ User: Привіт!  │ │ │
│  │           (WebRTC)               │  │  └────────────────┘ │ │
│  │                                  │  │                      │ │
│  │                                  │  │  ┌────────────────┐ │ │
│  │                                  │  │  │ AI: Вітаю!     │ │ │
│  │                                  │  │  │ Чим можу      │ │ │
│  │                                  │  │  │ допомогти?     │ │ │
│  │                                  │  │  └────────────────┘ │
│  │                                  │  │                      │ │
│  └──────────────────────────────────┘  │                      │ │
│                                         │  ...                 │ │
│  ┌──────────────────────────────────┐  │                      │ │
│  │  🎤 Hold to talk                 │  └──────────────────────┘ │
│  │  [Or type here...]      [Send]   │                          │
│  └──────────────────────────────────┘                          │
│                                                                   │
│  [Status: Connected] [Latency: 234ms] [Voice: mykyta]          │
└─────────────────────────────────────────────────────────────────┘
```

### Mobile Layout

```
┌──────────────────────────┐
│ ☰  AI Consultant    ⚙️  │
├──────────────────────────┤
│                          │
│   [Avatar Video]         │
│                          │
│                          │
│   (WebRTC stream)        │
│                          │
│                          │
├──────────────────────────┤
│ Messages...              │
│ - User: ...              │
│ - AI: ...                │
│ - ...                    │
├──────────────────────────┤
│  🎤  [Type message] 📤  │
└──────────────────────────┘
```

---

## 📡 WebRTC Client

### useWebRTC Hook

```typescript
// src/hooks/useWebRTC.ts
import { useEffect, useRef, useState, useCallback } from 'react';

export interface UseWebRTCOptions {
  sessionId: string;
  avatarServiceUrl: string;
  onAudioTrack?: (track: MediaStreamTrack) => void;
  onVideoTrack?: (track: MediaStreamTrack) => void;
  onError?: (error: Error) => void;
}

export interface UseWebRTCReturn {
  localStream: MediaStream | null;
  remoteStream: MediaStream | null;
  isConnected: boolean;
  isConnecting: boolean;
  error: Error | null;
  start: () => Promise<void>;
  stop: () => void;
  toggleAudio: () => void;
  toggleVideo: () => void;
  audioEnabled: boolean;
  videoEnabled: boolean;
}

export function useWebRTC(options: UseWebRTCOptions): UseWebRTCReturn {
  const {
    sessionId,
    avatarServiceUrl,
    onAudioTrack,
    onVideoTrack,
    onError,
  } = options;

  const [localStream, setLocalStream] = useState<MediaStream | null>(null);
  const [remoteStream, setRemoteStream] = useState<MediaStream | null>(null);
  const [isConnected, setIsConnected] = useState(false);
  const [isConnecting, setIsConnecting] = useState(false);
  const [error, setError] = useState<Error | null>(null);
  const [audioEnabled, setAudioEnabled] = useState(true);
  const [videoEnabled, setVideoEnabled] = useState(true);

  const peerConnectionRef = useRef<RTCPeerConnection | null>(null);
  const websocketRef = useRef<WebSocket | null>(null);

  const start = useCallback(async () => {
    try {
      setIsConnecting(true);
      setError(null);

      // 1. Get user media (microphone)
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: {
          echoCancellation: true,
          noiseSuppression: true,
          autoGainControl: true,
          sampleRate: 16000,
          channelCount: 1,
        },
        video: false, // Avatar only
      });
      setLocalStream(stream);

      // 2. Create peer connection
      const pc = new RTCPeerConnection({
        iceServers: [
          { urls: 'stun:stun.l.google.com:19302' },
          { urls: 'stun:stun1.l.google.com:19302' },
        ],
      });
      peerConnectionRef.current = pc;

      // 3. Add local audio track
      stream.getTracks().forEach((track) => {
        pc.addTrack(track, stream);
      });

      // 4. Handle remote tracks
      pc.ontrack = (event) => {
        const remote = new MediaStream();
        event.streams[0].getTracks().forEach((track) => {
          remote.addTrack(track);

          if (track.kind === 'audio' && onAudioTrack) {
            onAudioTrack(track);
          } else if (track.kind === 'video' && onVideoTrack) {
            onVideoTrack(track);
          }
        });
        setRemoteStream(remote);
      };

      // 5. Handle ICE candidates
      pc.onicecandidate = (event) => {
        if (event.candidate && websocketRef.current) {
          websocketRef.current.send(
            JSON.stringify({
              type: 'ice-candidate',
              candidate: event.candidate,
            })
          );
        }
      };

      // 6. Connect to signaling
      const wsUrl = `${avatarServiceUrl.replace('http', 'ws')}/ws/sessions/${sessionId}`;
      const ws = new WebSocket(wsUrl);
      websocketRef.current = ws;

      ws.onopen = async () => {
        // Create offer
        const offer = await pc.createOffer();
        await pc.setLocalDescription(offer);

        ws.send(
          JSON.stringify({
            type: 'offer',
            sdp: offer.sdp,
          })
        );
      };

      ws.onmessage = async (event) => {
        const message = JSON.parse(event.data);

        if (message.type === 'answer') {
          await pc.setRemoteDescription(
            new RTCSessionDescription({
              type: 'answer',
              sdp: message.sdp,
            })
          );
          setIsConnected(true);
          setIsConnecting(false);
        } else if (message.type === 'ice-candidate') {
          await pc.addIceCandidate(new RTCIceCandidate(message.candidate));
        } else if (message.type === 'error') {
          throw new Error(message.message);
        }
      };

      ws.onerror = (e) => {
        throw new Error('WebSocket error');
      };

      ws.onclose = () => {
        setIsConnected(false);
      };

    } catch (err) {
      const error = err as Error;
      setError(error);
      setIsConnecting(false);
      if (onError) onError(error);
    }
  }, [sessionId, avatarServiceUrl, onAudioTrack, onVideoTrack, onError]);

  const stop = useCallback(() => {
    if (peerConnectionRef.current) {
      peerConnectionRef.current.close();
      peerConnectionRef.current = null;
    }
    if (websocketRef.current) {
      websocketRef.current.close();
      websocketRef.current = null;
    }
    if (localStream) {
      localStream.getTracks().forEach((track) => track.stop());
      setLocalStream(null);
    }
    setRemoteStream(null);
    setIsConnected(false);
  }, [localStream]);

  const toggleAudio = useCallback(() => {
    if (localStream) {
      const audioTrack = localStream.getAudioTracks()[0];
      if (audioTrack) {
        audioTrack.enabled = !audioTrack.enabled;
        setAudioEnabled(audioTrack.enabled);
      }
    }
  }, [localStream]);

  const toggleVideo = useCallback(() => {
    if (localStream) {
      const videoTrack = localStream.getVideoTracks()[0];
      if (videoTrack) {
        videoTrack.enabled = !videoTrack.enabled;
        setVideoEnabled(videoTrack.enabled);
      }
    }
  }, [localStream]);

  useEffect(() => {
    return () => {
      stop();
    };
  }, [stop]);

  return {
    localStream,
    remoteStream,
    isConnected,
    isConnecting,
    error,
    start,
    stop,
    toggleAudio,
    toggleVideo,
    audioEnabled,
    videoEnabled,
  };
}
```

### AvatarVideo Component

```typescript
// src/components/avatar/AvatarVideo.tsx
'use client';

import { useEffect, useRef, useState } from 'react';
import { useWebRTC } from '@/hooks/useWebRTC';
import { AvatarFallback } from './AvatarFallback';
import { Button } from '@/components/ui/button';
import { Mic, MicOff, Phone, PhoneOff } from 'lucide-react';
import { cn } from '@/lib/utils';

interface AvatarVideoProps {
  sessionId: string;
  avatarServiceUrl: string;
  onError?: (error: Error) => void;
}

export function AvatarVideo({
  sessionId,
  avatarServiceUrl,
  onError,
}: AvatarVideoProps) {
  const videoRef = useRef<HTMLVideoElement>(null);
  const [isStarted, setIsStarted] = useState(false);

  const {
    remoteStream,
    isConnected,
    isConnecting,
    error,
    start,
    stop,
    toggleAudio,
    audioEnabled,
  } = useWebRTC({
    sessionId,
    avatarServiceUrl,
    onError,
  });

  // Attach remote stream to video element
  useEffect(() => {
    if (videoRef.current && remoteStream) {
      videoRef.current.srcObject = remoteStream;
    }
  }, [remoteStream]);

  const handleStart = async () => {
    await start();
    setIsStarted(true);
  };

  const handleStop = () => {
    stop();
    setIsStarted(false);
  };

  if (error) {
    return (
      <AvatarFallback
        message="Не вдалося підключитися до аватара"
        error={error}
      />
    );
  }

  return (
    <div className="relative w-full h-full bg-gray-900 rounded-lg overflow-hidden">
      {/* Video element */}
      <video
        ref={videoRef}
        autoPlay
        playsInline
        muted={false}
        className={cn(
          'w-full h-full object-cover transition-opacity duration-500',
          isConnected ? 'opacity-100' : 'opacity-0'
        )}
      />

      {/* Fallback when not connected */}
      {!isConnected && (
        <div className="absolute inset-0 flex items-center justify-center">
          <AvatarFallback
            message={
              isConnecting
                ? 'Підключення до аватара...'
                : 'Натисніть "Почати" для запуску'
            }
          />
        </div>
      )}

      {/* Connection status */}
      {isStarted && (
        <div className="absolute top-4 left-4 flex items-center gap-2 bg-black/50 text-white px-3 py-1 rounded-full text-sm">
          <div
            className={cn(
              'w-2 h-2 rounded-full',
              isConnected ? 'bg-green-500 animate-pulse' : 'bg-yellow-500'
            )}
          />
          <span>{isConnected ? 'Підключено' : 'З'єднання...'}</span>
        </div>
      )}

      {/* Controls */}
      <div className="absolute bottom-4 left-1/2 -translate-x-1/2 flex items-center gap-3">
        {!isStarted ? (
          <Button
            size="lg"
            onClick={handleStart}
            disabled={isConnecting}
            className="rounded-full"
          >
            <Phone className="w-5 h-5 mr-2" />
            Почати розмову
          </Button>
        ) : (
          <>
            <Button
              size="icon"
              variant={audioEnabled ? 'default' : 'destructive'}
              onClick={toggleAudio}
              className="rounded-full"
            >
              {audioEnabled ? (
                <Mic className="w-5 h-5" />
              ) : (
                <MicOff className="w-5 h-5" />
              )}
            </Button>
            <Button
              size="lg"
              variant="destructive"
              onClick={handleStop}
              className="rounded-full"
            >
              <PhoneOff className="w-5 h-5 mr-2" />
              Завершити
            </Button>
          </>
        )}
      </div>
    </div>
  );
}
```

### AvatarFallback Component

```typescript
// src/components/avatar/AvatarFallback.tsx
import Image from 'next/image';
import { AlertCircle } from 'lucide-react';

interface AvatarFallbackProps {
  message?: string;
  error?: Error;
}

export function AvatarFallback({ message, error }: AvatarFallbackProps) {
  return (
    <div className="flex flex-col items-center justify-center gap-4 p-8 text-center">
      <div className="relative w-48 h-48 rounded-full overflow-hidden border-4 border-gray-700">
        <Image
          src="/avatar.jpg"
          alt="Avatar"
          fill
          className="object-cover"
          priority
        />
      </div>

      {message && (
        <p className="text-white text-lg max-w-md">{message}</p>
      )}

      {error && (
        <div className="flex items-center gap-2 text-red-400">
          <AlertCircle className="w-4 h-4" />
          <span className="text-sm">{error.message}</span>
        </div>
      )}
    </div>
  );
}
```

---

## 🎙️ Voice Input/Output

### useVoice Hook (Web Speech API)

```typescript
// src/hooks/useVoice.ts
import { useEffect, useRef, useState, useCallback } from 'react';

interface UseVoiceOptions {
  language?: string;
  continuous?: boolean;
  interimResults?: boolean;
  onResult?: (text: string, isFinal: boolean) => void;
  onError?: (error: Error) => void;
}

export function useVoice(options: UseVoiceOptions = {}) {
  const {
    language = 'uk-UA',
    continuous = true,
    interimResults = true,
    onResult,
    onError,
  } = options;

  const [isListening, setIsListening] = useState(false);
  const [transcript, setTranscript] = useState('');
  const [isSupported, setIsSupported] = useState(false);

  const recognitionRef = useRef<any>(null);

  useEffect(() => {
    if (typeof window !== 'undefined') {
      const SpeechRecognition =
        (window as any).SpeechRecognition ||
        (window as any).webkitSpeechRecognition;

      setIsSupported(!!SpeechRecognition);

      if (SpeechRecognition) {
        const recognition = new SpeechRecognition();
        recognition.lang = language;
        recognition.continuous = continuous;
        recognition.interimResults = interimResults;

        recognition.onresult = (event: any) => {
          let finalTranscript = '';
          let interimTranscript = '';

          for (let i = event.resultIndex; i < event.results.length; i++) {
            const transcript = event.results[i][0].transcript;
            if (event.results[i].isFinal) {
              finalTranscript += transcript;
            } else {
              interimTranscript += transcript;
            }
          }

          const text = finalTranscript || interimTranscript;
          setTranscript(text);

          if (onResult) {
            onResult(text, !!finalTranscript);
          }
        };

        recognition.onerror = (event: any) => {
          const error = new Error(event.error);
          if (onError) onError(error);
          setIsListening(false);
        };

        recognition.onend = () => {
          setIsListening(false);
        };

        recognitionRef.current = recognition;
      }
    }
  }, [language, continuous, interimResults, onResult, onError]);

  const start = useCallback(() => {
    if (recognitionRef.current && !isListening) {
      recognitionRef.current.start();
      setIsListening(true);
    }
  }, [isListening]);

  const stop = useCallback(() => {
    if (recognitionRef.current && isListening) {
      recognitionRef.current.stop();
      setIsListening(false);
    }
  }, [isListening]);

  const reset = useCallback(() => {
    setTranscript('');
  }, []);

  return {
    isListening,
    transcript,
    isSupported,
    start,
    stop,
    reset,
  };
}
```

### useAudioRecorder Hook (для STT Service)

```typescript
// src/hooks/useAudioRecorder.ts
import { useEffect, useRef, useState, useCallback } from 'react';

interface UseAudioRecorderOptions {
  sampleRate?: number;
  onDataAvailable?: (blob: Blob) => void;
}

export function useAudioRecorder(options: UseAudioRecorderOptions = {}) {
  const { sampleRate = 16000, onDataAvailable } = options;

  const [isRecording, setIsRecording] = useState(false);
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const chunksRef = useRef<Blob[]>([]);

  const start = useCallback(async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: {
          sampleRate,
          channelCount: 1,
          echoCancellation: true,
          noiseSuppression: true,
        },
      });
      streamRef.current = stream;

      const mediaRecorder = new MediaRecorder(stream);
      mediaRecorderRef.current = mediaRecorder;
      chunksRef.current = [];

      mediaRecorder.ondataavailable = (event) => {
        if (event.data.size > 0) {
          chunksRef.current.push(event.data);
        }
      };

      mediaRecorder.onstop = () => {
        const blob = new Blob(chunksRef.current, {
          type: 'audio/webm',
        });
        if (onDataAvailable) {
          onDataAvailable(blob);
        }
        chunksRef.current = [];

        // Cleanup
        if (streamRef.current) {
          streamRef.current.getTracks().forEach((t) => t.stop());
        }
      };

      mediaRecorder.start();
      setIsRecording(true);
    } catch (err) {
      console.error('Failed to start recording:', err);
    }
  }, [sampleRate, onDataAvailable]);

  const stop = useCallback(() => {
    if (mediaRecorderRef.current && isRecording) {
      mediaRecorderRef.current.stop();
      setIsRecording(false);
    }
  }, [isRecording]);

  useEffect(() => {
    return () => {
      if (streamRef.current) {
        streamRef.current.getTracks().forEach((t) => t.stop());
      }
    };
  }, []);

  return { isRecording, start, stop };
}
```

### VoiceButton Component

```typescript
// src/components/voice/VoiceButton.tsx
'use client';

import { Mic, MicOff, Loader2 } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { cn } from '@/lib/utils';

interface VoiceButtonProps {
  isListening: boolean;
  isProcessing?: boolean;
  onStart: () => void;
  onStop: () => void;
  disabled?: boolean;
}

export function VoiceButton({
  isListening,
  isProcessing = false,
  onStart,
  onStop,
  disabled = false,
}: VoiceButtonProps) {
  const handleClick = () => {
    if (isProcessing) return;
    if (isListening) {
      onStop();
    } else {
      onStart();
    }
  };

  return (
    <Button
      type="button"
      size="lg"
      variant={isListening ? 'destructive' : 'default'}
      onClick={handleClick}
      disabled={disabled || isProcessing}
      className={cn(
        'rounded-full w-14 h-14 p-0 transition-all',
        isListening && 'animate-pulse'
      )}
      aria-label={isListening ? 'Зупинити запис' : 'Почати запис'}
    >
      {isProcessing ? (
        <Loader2 className="w-6 h-6 animate-spin" />
      ) : isListening ? (
        <MicOff className="w-6 h-6" />
      ) : (
        <Mic className="w-6 h-6" />
      )}
    </Button>
  );
}
```

### VoiceVisualizer Component

```typescript
// src/components/voice/VoiceVisualizer.tsx
'use client';

import { useEffect, useRef } from 'react';

interface VoiceVisualizerProps {
  stream: MediaStream | null;
  isActive: boolean;
}

export function VoiceVisualizer({ stream, isActive }: VoiceVisualizerProps) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const animationRef = useRef<number>();

  useEffect(() => {
    if (!stream || !isActive || !canvasRef.current) return;

    const audioContext = new AudioContext();
    const source = audioContext.createMediaStreamSource(stream);
    const analyser = audioContext.createAnalyser();
    analyser.fftSize = 256;
    source.connect(analyser);

    const canvas = canvasRef.current;
    const ctx = canvas.getContext('2d')!;
    const bufferLength = analyser.frequencyBinCount;
    const dataArray = new Uint8Array(bufferLength);

    const draw = () => {
      analyser.getByteTimeDomainData(dataArray);

      ctx.fillStyle = 'rgb(20, 20, 20)';
      ctx.fillRect(0, 0, canvas.width, canvas.height);

      ctx.lineWidth = 2;
      ctx.strokeStyle = 'rgb(100, 200, 255)';
      ctx.beginPath();

      const sliceWidth = canvas.width / bufferLength;
      let x = 0;

      for (let i = 0; i < bufferLength; i++) {
        const v = dataArray[i] / 128.0;
        const y = (v * canvas.height) / 2;

        if (i === 0) {
          ctx.moveTo(x, y);
        } else {
          ctx.lineTo(x, y);
        }

        x += sliceWidth;
      }

      ctx.lineTo(canvas.width, canvas.height / 2);
      ctx.stroke();

      animationRef.current = requestAnimationFrame(draw);
    };

    draw();

    return () => {
      if (animationRef.current) {
        cancelAnimationFrame(animationRef.current);
      }
      audioContext.close();
    };
  }, [stream, isActive]);

  if (!isActive) return null;

  return (
    <canvas
      ref={canvasRef}
      width={300}
      height={60}
      className="rounded-md"
    />
  );
}
```

---

## 💬 Chat Interface

### ChatInput Component

```typescript
// src/components/chat/ChatInput.tsx
'use client';

import { useState, KeyboardEvent } from 'react';
import { Send, Loader2 } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Textarea } from '@/components/ui/textarea';
import { VoiceButton } from '@/components/voice/VoiceButton';

interface ChatInputProps {
  onSend: (message: string) => Promise<void>;
  onVoiceStart?: () => void;
  onVoiceStop?: () => void;
  isListening?: boolean;
  isProcessing?: boolean;
  disabled?: boolean;
  placeholder?: string;
}

export function ChatInput({
  onSend,
  onVoiceStart,
  onVoiceStop,
  isListening = false,
  isProcessing = false,
  disabled = false,
  placeholder = 'Введіть повідомлення...',
}: ChatInputProps) {
  const [message, setMessage] = useState('');

  const handleSend = async () => {
    if (!message.trim() || isProcessing) return;
    
    const text = message.trim();
    setMessage('');
    
    try {
      await onSend(text);
    } catch (err) {
      console.error('Failed to send message:', err);
      setMessage(text); // Restore message on error
    }
  };

  const handleKeyDown = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  return (
    <div className="flex items-end gap-2 p-4 bg-white dark:bg-gray-800 border-t">
      {onVoiceStart && onVoiceStop && (
        <VoiceButton
          isListening={isListening}
          isProcessing={isProcessing}
          onStart={onVoiceStart}
          onStop={onVoiceStop}
          disabled={disabled}
        />
      )}

      <Textarea
        value={message}
        onChange={(e) => setMessage(e.target.value)}
        onKeyDown={handleKeyDown}
        placeholder={placeholder}
        disabled={disabled || isProcessing}
        rows={1}
        className="resize-none min-h-[40px] max-h-[120px]"
      />

      <Button
        type="button"
        onClick={handleSend}
        disabled={!message.trim() || isProcessing}
        size="icon"
        className="rounded-full"
      >
        {isProcessing ? (
          <Loader2 className="w-4 h-4 animate-spin" />
        ) : (
          <Send className="w-4 h-4" />
        )}
      </Button>
    </div>
  );
}
```

### ChatMessage Component

```typescript
// src/components/chat/ChatMessage.tsx
import { format } from 'date-fns';
import { uk } from 'date-fns/locale';
import { User, Bot } from 'lucide-react';
import { cn } from '@/lib/utils';

interface ChatMessageProps {
  role: 'user' | 'assistant';
  content: string;
  timestamp?: Date;
  isLoading?: boolean;
}

export function ChatMessage({
  role,
  content,
  timestamp,
  isLoading = false,
}: ChatMessageProps) {
  const isUser = role === 'user';

  return (
    <div
      className={cn(
        'flex gap-3 p-4 animate-in fade-in slide-in-from-bottom-2',
        isUser ? 'flex-row-reverse' : 'flex-row'
      )}
    >
      {/* Avatar */}
      <div
        className={cn(
          'flex-shrink-0 w-8 h-8 rounded-full flex items-center justify-center',
          isUser
            ? 'bg-blue-500 text-white'
            : 'bg-purple-500 text-white'
        )}
      >
        {isUser ? <User className="w-4 h-4" /> : <Bot className="w-4 h-4" />}
      </div>

      {/* Message bubble */}
      <div
        className={cn(
          'flex flex-col max-w-[70%]',
          isUser ? 'items-end' : 'items-start'
        )}
      >
        <div
          className={cn(
            'rounded-2xl px-4 py-2 break-words',
            isUser
              ? 'bg-blue-500 text-white rounded-br-none'
              : 'bg-gray-100 dark:bg-gray-700 text-gray-900 dark:text-gray-100 rounded-bl-none'
          )}
        >
          {isLoading ? (
            <div className="flex gap-1">
              <div className="w-2 h-2 bg-current rounded-full animate-bounce" style={{ animationDelay: '0ms' }} />
              <div className="w-2 h-2 bg-current rounded-full animate-bounce" style={{ animationDelay: '150ms' }} />
              <div className="w-2 h-2 bg-current rounded-full animate-bounce" style={{ animationDelay: '300ms' }} />
            </div>
          ) : (
            <p className="whitespace-pre-wrap text-sm">{content}</p>
          )}
        </div>

        {timestamp && (
          <span className="text-xs text-gray-500 mt-1 px-2">
            {format(timestamp, 'HH:mm', { locale: uk })}
          </span>
        )}
      </div>
    </div>
  );
}
```

### ChatMessages Component

```typescript
// src/components/chat/ChatMessages.tsx
'use client';

import { useEffect, useRef } from 'react';
import { ChatMessage } from './ChatMessage';
import type { Message } from '@/types/chat';

interface ChatMessagesProps {
  messages: Message[];
  isTyping?: boolean;
}

export function ChatMessages({ messages, isTyping = false }: ChatMessagesProps) {
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages, isTyping]);

  return (
    <div
      ref={scrollRef}
      className="flex-1 overflow-y-auto bg-gray-50 dark:bg-gray-900"
    >
      {messages.length === 0 && (
        <div className="flex flex-col items-center justify-center h-full text-center p-8">
          <h3 className="text-xl font-semibold text-gray-700 dark:text-gray-300">
            Привіт! 👋
          </h3>
          <p className="text-gray-500 dark:text-gray-400 mt-2 max-w-md">
            Я ваш віртуальний консультант. Поставте мені питання про вступ,
            спеціальності, факультети або документи.
          </p>
        </div>
      )}

      {messages.map((message) => (
        <ChatMessage
          key={message.id}
          role={message.role}
          content={message.content}
          timestamp={message.timestamp}
        />
      ))}

      {isTyping && (
        <ChatMessage
          role="assistant"
          content=""
          isLoading
        />
      )}
    </div>
  );
}
```

---

## 🔌 WebSocket Integration

### useChat Hook

```typescript
// src/hooks/useChat.ts
import { useState, useCallback, useRef } from 'react';
import { useSession } from './useSession';
import type { Message } from '@/types/chat';

export function useChat() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [isTyping, setIsTyping] = useState(false);
  const [error, setError] = useState<Error | null>(null);
  
  const { sessionId } = useSession();
  const wsRef = useRef<WebSocket | null>(null);

  const connect = useCallback(() => {
    if (!sessionId) return;
    
    const wsUrl = `${process.env.NEXT_PUBLIC_WS_URL || 'ws://localhost:8000'}/ws/sessions/${sessionId}`;
    const ws = new WebSocket(wsUrl);
    wsRef.current = ws;

    ws.onmessage = (event) => {
      const data = JSON.parse(event.data);
      
      if (data.type === 'chat_response') {
        setIsTyping(false);
        setMessages((prev) => [
          ...prev,
          {
            id: `msg-${Date.now()}`,
            role: 'assistant',
            content: data.content,
            timestamp: new Date(),
          },
        ]);
      } else if (data.type === 'typing') {
        setIsTyping(true);
      } else if (data.type === 'error') {
        setError(new Error(data.message));
        setIsTyping(false);
      }
    };

    ws.onerror = (e) => {
      setError(new Error('WebSocket error'));
    };

    ws.onclose = () => {
      // Auto-reconnect after delay
      setTimeout(() => connect(), 3000);
    };
  }, [sessionId]);

  const sendMessage = useCallback(
    async (content: string) => {
      if (!content.trim()) return;
      
      // Add user message
      const userMessage: Message = {
        id: `msg-${Date.now()}`,
        role: 'user',
        content,
        timestamp: new Date(),
      };
      setMessages((prev) => [...prev, userMessage]);
      setIsTyping(true);

      // Send via WebSocket
      if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
        wsRef.current.send(
          JSON.stringify({
            type: 'chat',
            content,
          })
        );
      } else {
        // Fallback to REST API
        try {
          const response = await fetch('/api/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
              message: content,
              sessionId,
            }),
          });
          const data = await response.json();
          
          setIsTyping(false);
          setMessages((prev) => [
            ...prev,
            {
              id: `msg-${Date.now()}`,
              role: 'assistant',
              content: data.response,
              timestamp: new Date(),
            },
          ]);
        } catch (err) {
          setError(err as Error);
          setIsTyping(false);
        }
      }
    },
    [sessionId]
  );

  const clearMessages = useCallback(() => {
    setMessages([]);
  }, []);

  return {
    messages,
    isTyping,
    error,
    sendMessage,
    clearMessages,
    connect,
  };
}
```

### useSession Hook

```typescript
// src/hooks/useSession.ts
import { create } from 'zustand';
import { persist } from 'zustand/middleware';
import { useEffect } from 'react';

interface SessionState {
  sessionId: string | null;
  userId: string | null;
  createdAt: string | null;
  setSession: (id: string, userId?: string) => void;
  clearSession: () => void;
}

export const useSessionStore = create<SessionState>()(
  persist(
    (set) => ({
      sessionId: null,
      userId: null,
      createdAt: null,
      setSession: (sessionId, userId) =>
        set({
          sessionId,
          userId: userId || 'anonymous',
          createdAt: new Date().toISOString(),
        }),
      clearSession: () =>
        set({
          sessionId: null,
          userId: null,
          createdAt: null,
        }),
    }),
    { name: 'ai-consultant-session' }
  )
);

export function useSession() {
  const { sessionId, userId, setSession, clearSession } = useSessionStore();

  useEffect(() => {
    // Create session if not exists
    if (!sessionId) {
      const newSessionId = `sess-${Date.now()}-${Math.random().toString(36).substr(2, 9)}`;
      setSession(newSessionId);
    }
  }, [sessionId, setSession]);

  return {
    sessionId,
    userId,
    setSession,
    clearSession,
  };
}
```

---

## 📄 Головна Сторінка

```typescript
// src/app/chat/page.tsx
'use client';

import { useState, useEffect } from 'react';
import { AvatarVideo } from '@/components/avatar/AvatarVideo';
import { ChatMessages } from '@/components/chat/ChatMessages';
import { ChatInput } from '@/components/chat/ChatInput';
import { VoiceVisualizer } from '@/components/voice/VoiceVisualizer';
import { useChat } from '@/hooks/useChat';
import { useSession } from '@/hooks/useSession';
import { useVoice } from '@/hooks/useVoice';

export default function ChatPage() {
  const { sessionId } = useSession();
  const { messages, isTyping, sendMessage } = useChat();
  const [stream, setStream] = useState<MediaStream | null>(null);

  const voice = useVoice({
    language: 'uk-UA',
    onResult: (text, isFinal) => {
      if (isFinal && text.trim()) {
        sendMessage(text);
        voice.reset();
      }
    },
  });

  const handleSend = async (message: string) => {
    await sendMessage(message);
  };

  const handleVoiceStart = async () => {
    const mediaStream = await navigator.mediaDevices.getUserMedia({
      audio: true,
    });
    setStream(mediaStream);
    voice.start();
  };

  const handleVoiceStop = () => {
    voice.stop();
    if (stream) {
      stream.getTracks().forEach((t) => t.stop());
      setStream(null);
    }
  };

  if (!sessionId) {
    return <div>Loading...</div>;
  }

  const avatarServiceUrl = process.env.NEXT_PUBLIC_AVATAR_URL || 'http://localhost:8001';

  return (
    <div className="flex h-screen bg-gray-100 dark:bg-gray-900">
      {/* Avatar panel */}
      <div className="flex-1 flex flex-col p-4">
        <div className="flex-1 relative bg-black rounded-2xl overflow-hidden">
          <AvatarVideo
            sessionId={sessionId}
            avatarServiceUrl={avatarServiceUrl}
          />
          
          {voice.isListening && (
            <div className="absolute bottom-24 left-1/2 -translate-x-1/2">
              <VoiceVisualizer stream={stream} isActive={voice.isListening} />
            </div>
          )}
        </div>
      </div>

      {/* Chat panel */}
      <div className="w-96 flex flex-col bg-white dark:bg-gray-800 border-l">
        <div className="p-4 border-b">
          <h2 className="text-lg font-semibold">Розмова</h2>
          <p className="text-sm text-gray-500">
            Сесія: {sessionId.substring(0, 12)}...
          </p>
        </div>

        <ChatMessages messages={messages} isTyping={isTyping} />

        <ChatInput
          onSend={handleSend}
          onVoiceStart={handleVoiceStart}
          onVoiceStop={handleVoiceStop}
          isListening={voice.isListening}
          isProcessing={isTyping}
          disabled={!voice.isSupported}
        />
      </div>
    </div>
  );
}
```

---

## 🎨 Стилізація (Tailwind)

### tailwind.config.ts

```typescript
// tailwind.config.ts
import type { Config } from 'tailwindcss';

const config: Config = {
  content: [
    './src/**/*.{js,ts,jsx,tsx,mdx}',
  ],
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        primary: {
          50: '#f0f9ff',
          500: '#0ea5e9',
          600: '#0284c7',
          700: '#0369a1',
        },
      },
      animation: {
        'pulse-slow': 'pulse 3s cubic-bezier(0.4, 0, 0.6, 1) infinite',
        'fade-in': 'fadeIn 0.3s ease-in',
      },
      keyframes: {
        fadeIn: {
          '0%': { opacity: '0', transform: 'translateY(10px)' },
          '100%': { opacity: '1', transform: 'translateY(0)' },
        },
      },
    },
  },
  plugins: [],
};

export default config;
```

### globals.css

```css
/* src/app/globals.css */
@tailwind base;
@tailwind components;
@tailwind utilities;

@layer base {
  body {
    @apply bg-gray-50 text-gray-900 dark:bg-gray-900 dark:text-gray-100;
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
  }
}

@layer utilities {
  .scrollbar-hide {
    -ms-overflow-style: none;
    scrollbar-width: none;
  }
  .scrollbar-hide::-webkit-scrollbar {
    display: none;
  }
}

/* Custom scrollbar */
::-webkit-scrollbar {
  width: 8px;
  height: 8px;
}
::-webkit-scrollbar-track {
  @apply bg-gray-100;
}
::-webkit-scrollbar-thumb {
  @apply bg-gray-400 rounded-full;
}
::-webkit-scrollbar-thumb:hover {
  @apply bg-gray-500;
}
```

---

## 📦 package.json

```json
{
  "name": "ai-avatar-consultant-frontend",
  "version": "1.0.0",
  "private": true,
  "scripts": {
    "dev": "next dev",
    "build": "next build",
    "start": "next start",
    "lint": "next lint",
    "type-check": "tsc --noEmit"
  },
  "dependencies": {
    "next": "^14.2.0",
    "react": "^18.3.0",
    "react-dom": "^18.3.0",
    "typescript": "^5.4.0",
    "tailwindcss": "^3.4.0",
    "zustand": "^4.5.0",
    "lucide-react": "^0.400.0",
    "date-fns": "^3.6.0",
    "class-variance-authority": "^0.7.0",
    "clsx": "^2.1.0",
    "tailwind-merge": "^2.3.0"
  },
  "devDependencies": {
    "@types/node": "^20.12.0",
    "@types/react": "^18.3.0",
    "@types/react-dom": "^18.3.0",
    "autoprefixer": "^10.4.0",
    "postcss": "^8.4.0",
    "eslint": "^8.57.0",
    "eslint-config-next": "^14.2.0"
  }
}
```

---

## 🐳 Dockerfile

```dockerfile
# frontend/Dockerfile
FROM node:20-alpine AS builder

WORKDIR /app

# Copy package files
COPY package*.json ./
RUN npm ci

# Copy source
COPY . .

# Build
RUN npm run build

# Production
FROM node:20-alpine AS runner

WORKDIR /app

ENV NODE_ENV=production

# Copy built app
COPY --from=builder /app/.next ./.next
COPY --from=builder /app/public ./public
COPY --from=builder /app/node_modules ./node_modules
COPY --from=builder /app/package.json ./package.json

EXPOSE 3000

CMD ["npm", "start"]
```

---

## 📋 TODO

- [ ] Mobile gestures
- [ ] Dark mode toggle
- [ ] i18n support
- [ ] PWA features (offline)
- [ ] Accessibility improvements
- [ ] E2E tests (Playwright)
- [ ] Performance optimization
- [ ] Analytics integration

---

**Версія**: 1.0  
**Статус**: ✅ Готово до реалізації
