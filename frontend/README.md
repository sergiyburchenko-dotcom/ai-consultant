# Frontend — AI Consultant

Next.js 14 UI for the AI University Consultant. Features:

- 💬 **Chat interface** with WebSocket streaming
- 🎭 **Avatar player** with WebRTC (LivePortrait)
- 🎤 **Voice input** via Web Audio API (Faster-Whisper STT)
- 🔊 **TTS playback** (Silero Ukrainian voices)
- 🌓 **Light/dark theme**, Ukrainian/English i18n
- 📱 **Responsive** (mobile + desktop)
- 💾 **Local persistence** (Zustand + localStorage)

## Stack

- **Next.js 14** (App Router) + **TypeScript**
- **Tailwind CSS** for styling
- **Zustand** for state (chat, settings)
- **TanStack Query** for server state
- **Framer Motion** for animations
- **Lucide** for icons
- **Web Audio API** for recording
- **WebRTC** for avatar streaming

## Quick Start

```bash
# Install
npm install

# Dev server
npm run dev
# → http://localhost:3000

# Production
npm run build
npm start
```

## Structure

```
frontend/
├── app/                  # Next.js App Router
│   ├── layout.tsx        # Root layout
│   ├── page.tsx          # Home
│   ├── chat/             # Chat page
│   └── settings/         # Settings page
├── components/
│   ├── ui/               # Base UI (Button, Card)
│   ├── chat/             # ChatContainer, MessageList, Input
│   ├── avatar/           # AvatarPlayer (WebRTC)
│   └── layout/           # Header
├── hooks/
│   ├── useChat.ts        # WebSocket chat
│   ├── useMicrophone.ts  # Audio recording
│   ├── useAudioPlayback.ts
│   └── useWebRTC.ts      # Avatar streaming
├── lib/
│   ├── api/              # Backend, TTS, STT, Avatar clients
│   ├── store/            # Zustand stores
│   ├── i18n/             # Ukrainian + English
│   ├── types/            # TS types
│   └── utils/            # cn, audio helpers
├── public/
└── package.json
```

## Environment

See `.env.example`. Key vars:

- `NEXT_PUBLIC_BACKEND_URL` — backend API
- `NEXT_PUBLIC_WS_URL` — WebSocket
- `NEXT_PUBLIC_AVATAR_SERVICE_URL` — avatar service
- `NEXT_PUBLIC_TTS_SERVICE_URL` — TTS
- `NEXT_PUBLIC_STT_SERVICE_URL` — STT

## Features Detail

### Chat

- WebSocket streaming via `/api/v1/chat/ws`
- Auto-reconnect on disconnect
- Message history persisted to localStorage
- Auto-scroll to latest message
- Markdown rendering (via `react-markdown`)

### Avatar

- WebRTC peer connection to avatar-service
- Mute/unmute, fullscreen controls
- Auto-plays when assistant speaks
- Graceful fallback when disabled

### Voice Input

- MediaRecorder + Web Audio API
- Auto silence detection (stops after 1.5s of silence)
- Sends WAV to STT service
- Auto-fills message textarea

### TTS

- Click speaker icon next to assistant messages
- Ukrainian voices: Оксана (female) / Богдан (male)
- Adjustable speed (0.5x — 2x)
- MP3 streaming

### Settings

- Theme: light / dark / system
- Language: uk / en
- All preferences persisted to localStorage

## Development

```bash
# Lint
npm run lint

# Type check
npm run type-check

# Tests
npm test
```

## Build for Production

```bash
docker build -t ai-consultant-frontend .
docker run -p 3000:3000 --env-file .env ai-consultant-frontend
```

## License

MIT
