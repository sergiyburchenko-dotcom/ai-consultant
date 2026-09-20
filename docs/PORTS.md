# AI Consultant — Port Reference

## Quick Summary

### Production (external)

| Port | Proto | Service | Purpose |
|------|-------|---------|---------|
| 80 | TCP | nginx | HTTP → redirect to HTTPS |
| 443 | TCP | nginx | HTTPS entry point |
| 3478 | TCP+UDP | coturn | STUN/TURN signaling |
| 49152-49200 | UDP | coturn | TURN relay media |

### Internal only (Docker network)

| Port | Service | Purpose |
|------|---------|---------|
| 3000 | frontend | Next.js |
| 3001 | grafana | Dashboard (restrict by IP) |
| 5432 | postgres | Database |
| 6379 | redis | Cache |
| 8000 | backend | FastAPI API |
| 8000 | orchestrator | A2A orchestrator |
| 8000 | chromadb | Vector DB |
| 8001 | avatar-service | LivePortrait |
| 8002 | stt-service | Whisper STT |
| 8003 | tts-service | Silero TTS |
| 8004 | llm-service | FastAPI LLM wrapper |
| 8080 | cadvisor | Container metrics |
| 8101 | faq-agent | A2A agent |
| 8102 | admission-agent | A2A agent |
| 8103 | faculty-agent | A2A agent |
| 8104 | career-agent | A2A agent |
| 8105 | documents-agent | A2A agent |
| 9090 | prometheus | Metrics (restrict by IP) |
| 9093 | alertmanager | Alerts (restrict by IP) |
| 9100 | node-exporter | System metrics |
| 9113 | nginx-exporter | Nginx metrics |
| 9121 | redis-exporter | Redis metrics |
| 9187 | postgres-exporter | Postgres metrics |
| 9400 | nvidia-gpu-exporter | GPU metrics |
| 11434 | ollama | LLM inference |

---

## Nginx Reverse Proxy Routes

All external traffic goes through nginx on port 80/443.

| Path | Upstream | Port |
|------|----------|------|
| `/` | frontend | 3000 |
| `/api/` | backend | 8000 |
| `/ws/` | backend | 8000 (WebSocket) |
| `/avatar/` | avatar-service | 8001 |
| `/stt/` | stt-service | 8002 |
| `/tts/` | tts-service | 8003 |

---

## Host Port Bindings (docker-compose)

```yaml
nginx:         80:80, 443:443
frontend:      3000:3000
orchestrator:  8000:8000
llm-service:   11434:11434, 8004:8004
stt-service:   8002:8002
tts-service:   8003:8003
avatar-service: 8001:8001
prometheus:    9090:9090
alertmanager:  9093:9093
grafana:       3001:3000
node-exporter: 9101:9100
nvidia-gpu-exporter: 9445:9400
cadvisor:      8080:8080
redis-exporter: 9121:9121
postgres-exporter: 9187:9187
nginx-exporter: 9113:9113
coturn:        3478:3478/tcp, 3478:3478/udp
               5349:5349/tcp, 5349:5349/udp
               49152-49200:49152-49200/udp
```

---

## Internal Service URLs

Used by services to communicate with each other inside Docker network.

| From | To | URL |
|------|----|-----|
| backend | llm-service | http://llm-service:8004 |
| backend | stt-service | http://stt-service:8002 |
| backend | tts-service | http://tts-service:8003 |
| backend | avatar-service | http://avatar-service:8001 |
| backend | orchestrator | http://orchestrator:8000 |
| orchestrator | faq-agent | http://faq-agent:8101 |
| orchestrator | admission-agent | http://admission-agent:8102 |
| orchestrator | faculty-agent | http://faculty-agent:8103 |
| orchestrator | career-agent | http://career-agent:8104 |
| orchestrator | documents-agent | http://documents-agent:8105 |
| agents | chromadb | http://chromadb:8000 |
| agents | llm-service | http://llm-service:8004 |
| agents | redis | redis://redis:6379 |
| backend | postgres | postgresql://postgres:5432 |
| backend | redis | redis://redis:6379 |
| llm-service | ollama | http://ollama:11434 |

---

## Browser URLs (via SSH tunnel in dev, via nginx in prod)

| URL | Target |
|-----|--------|
| http://localhost | frontend via nginx |
| http://localhost/api/ | backend via nginx |
| http://localhost/avatar/ | avatar-service via nginx |
| http://localhost/stt/ | stt-service via nginx |
| http://localhost/tts/ | tts-service via nginx |

---

## WebRTC (coturn)

| Directive | Value | File |
|-----------|-------|------|
| listening-port | 3478 | turnserver.conf |
| tls-listening-port | 5349 | turnserver.conf |
| min-port | 49152 | turnserver.conf |
| max-port | 49200 | turnserver.conf |
| realm | csai02.srv.karazin.ua | turnserver.conf |
| external-ip | 31.128.183.2 | turnserver.conf |
| credentials | consultant:consultant123 | turnserver.conf |

---

## UFW Production Rules

```bash
# Allow
sudo ufw allow 80/tcp       # HTTP
sudo ufw allow 443/tcp      # HTTPS
sudo ufw allow 3478/tcp     # coturn
sudo ufw allow 3478/udp     # coturn
sudo ufw allow 49152:49200/udp  # TURN relay

# Restrict monitoring to admin network
sudo ufw allow from 10.0.0.0/8 to any port 3001   # grafana
sudo ufw allow from 10.0.0.0/8 to any port 9090   # prometheus

# Block (remove existing rules)
sudo ufw delete allow 22382/tcp   # SSH (use VPN instead)
sudo ufw delete allow 3000/tcp    # frontend (via nginx)
sudo ufw delete allow 8000/tcp    # backend (via nginx)
sudo ufw delete allow 8001/tcp    # avatar (via nginx)
sudo ufw delete allow 8002/tcp    # stt (via nginx)
sudo ufw delete allow 8003/tcp    # tts (via nginx)
sudo ufw delete allow 8004/tcp    # llm (internal)
sudo ufw delete allow 11434/tcp   # ollama (internal)
```

---

## Disk Layout

| Device | Size | Filesystem | Mount | Purpose |
|--------|------|------------|-------|---------|
| /dev/nvme0n1p2 | 931 GB | ext4 | / | OS + Docker |
| /dev/nvme0n1p1 | 1 GB | vfat | /boot/efi | EFI boot |
| /dev/sda1 | **3.6 TB** | ext4 | /mnt/backup | Backups |

---

## Architecture Diagram

```
Internet
    │
    ▼
:443 nginx ─────────────────────────────────┐
    │                                        │
    ├─ / ──────────► frontend:3000           │
    ├─ /api/ ──────► backend:8000            │
    ├─ /ws/ ───────► backend:8000 (WS)       │
    ├─ /avatar/ ───► avatar-service:8001     │
    ├─ /stt/ ──────► stt-service:8002        │
    └─ /tts/ ──────► tts-service:8003        │
                                             │
WebRTC: Browser ──► :3478 coturn ────────────┘
                     │
                     ▼
               TURN relay (:49152-49200/udp)
                     │
                     ▼
              avatar-service:8001
```
