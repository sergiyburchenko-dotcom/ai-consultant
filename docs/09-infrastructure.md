# Специфікація: Infrastructure (Docker Compose)

## 📋 Зміст

1. [Огляд](#огляд)
2. [Системні Вимоги](#системні-вимоги)
3. [Docker Compose Configuration](#docker-compose-configuration)
4. [Networking](#networking)
5. [Volumes та Storage](#volumes-та-storage)
6. [GPU Configuration](#gpu-configuration)
7. [Environment Variables](#environment-variables)
8. [Scripts та Automation](#scripts-та-automation)
9. [Monitoring та Logging](#monitoring-та-logging)
10. [Deployment](#deployment)
11. [Troubleshooting](#troubleshooting)

---

## 🎯 Огляд

Повна інфраструктура проекту на основі Docker Compose з підтримкою:
- 12+ мікросервісів
- GPU acceleration (NVIDIA)
- Persistent storage
- Service discovery
- Health monitoring
- Auto-restart

### Архітектура

```
┌─────────────────────────────────────────────────────────────────────┐
│                    HOST: Ubuntu 24.04                                │
│                  128GB RAM, 16GB GPU, Intel i9                       │
├─────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  ┌──────────────────────────────────────────────────────────────┐  │
│  │              Docker Compose Stack                              │  │
│  │                                                                  │  │
│  │  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐      │  │
│  │  │ Frontend │  │ Backend  │  │  Avatar  │  │   LLM    │      │  │
│  │  │  :3000   │  │  :8000   │  │  :8001   │  │  :8004   │      │  │
│  │  └──────────┘  └──────────┘  └──────────┘  └──────────┘      │  │
│  │                                                                  │  │
│  │  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐      │  │
│  │  │   STT    │  │   TTS    │  │  Vector  │  │  Redis   │      │  │
│  │  │  :8002   │  │  :8003   │  │  :8006   │  │  :6379   │      │  │
│  │  └──────────┘  └──────────┘  └──────────┘  └──────────┘      │  │
│  │                                                                  │  │
│  │  ┌──────────────────────────────────────────────────────┐     │  │
│  │  │              A2A Agents                                │     │  │
│  │  │  Orchestrator:8000 | FAQ:8101 | Admission:8102        │     │  │
│  │  │  Faculty:8103 | Career:8104 | Documents:8105          │     │  │
│  │  └──────────────────────────────────────────────────────┘     │  │
│  │                                                                  │  │
│  │  ┌──────────┐  ┌──────────┐                                    │  │
│  │  │PostgreSQL│  │  Nginx   │                                    │  │
│  │  │  :5432   │  │  :80/443 │                                    │  │
│  │  └──────────┘  └──────────┘                                    │  │
│  │                                                                  │  │
│  └──────────────────────────────────────────────────────────────┘  │
│                                                                      │
│  GPU: 16GB (LivePortrait + Ollama + Whisper + BGE-M3)              │
│  RAM: 128GB (All services + buffer)                                 │
│  Storage: SSD з persistent volumes                                   │
│                                                                      │
└─────────────────────────────────────────────────────────────────────┘
```

---

## 💻 Системні Вимоги

### Мінімальні Вимоги

| Component | Мінімум | Рекомендовано | Production |
|-----------|---------|---------------|------------|
| **OS** | Ubuntu 22.04 | Ubuntu 24.04 | Ubuntu 24.04 |
| **CPU** | 8 cores | 16 cores | 32+ cores |
| **RAM** | 32 GB | 128 GB | 256 GB |
| **GPU** | NVIDIA 8GB | NVIDIA 16GB | NVIDIA 24GB+ |
| **Storage** | 100 GB SSD | 500 GB NVMe | 1 TB NVMe |
| **Network** | 100 Mbps | 1 Gbps | 10 Gbps |

### Необхідне ПЗ

```bash
# Docker
docker --version  # 24.0+

# Docker Compose
docker compose version  # v2.20+

# NVIDIA Container Toolkit
nvidia-container-toolkit --version

# NVIDIA Drivers
nvidia-smi  # Driver 535+
```

### Підготовка Хоста

```bash
# 1. Встановити Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo usermod -aG docker $USER

# 2. Встановити NVIDIA Container Toolkit
distribution=$(. /etc/os-release;echo $ID$VERSION_ID)
curl -fsSL https://nvidia.github.io/libnvidia-container/gpgkey | \
    sudo gpg --dearmor -o /usr/share/keyrings/nvidia-container-toolkit-keyring.gpg
curl -s -L https://nvidia.github.io/libnvidia-container/$distribution/libnvidia-container.list | \
    sed 's#deb https://#deb [signed-by=/usr/share/keyrings/nvidia-container-toolkit-keyring.gpg] https://#g' | \
    sudo tee /etc/apt/sources.list.d/nvidia-container-toolkit.list

sudo apt-get update
sudo apt-get install -y nvidia-container-toolkit
sudo nvidia-ctk runtime configure --runtime=docker
sudo systemctl restart docker

# 3. Перевірити GPU в Docker
docker run --rm --gpus all nvidia/cuda:12.1.1-base-ubuntu22.04 nvidia-smi
```

---

## 🐳 Docker Compose Configuration

### Повний docker-compose.yml

```yaml
# docker-compose.yml
version: '3.8'

# ============================================
# Networks
# ============================================
networks:
  agent-network:
    driver: bridge
    name: ai-consultant-network
    ipam:
      config:
        - subnet: 172.20.0.0/16

# ============================================
# Volumes
# ============================================
volumes:
  # Ollama models
  ollama-data:
    name: ollama-data
    
  # Whisper models
  whisper-data:
    name: whisper-data
    
  # ChromaDB
  chromadb-data:
    name: chromadb-data
    
  # PostgreSQL
  postgres-data:
    name: postgres-data
    
  # Redis
  redis-data:
    name: redis-data
    
  # Avatar models
  avatar-models:
    name: avatar-models
    
  # Knowledge base
  knowledge-data:
    name: knowledge-data
    
  # Static files
  static-files:
    name: static-files

# ============================================
# Services
# ============================================
services:
  # ========================================
  # Nginx Reverse Proxy
  # ========================================
  nginx:
    image: nginx:1.25-alpine
    container_name: ai-consultant-nginx
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx/nginx.conf:/etc/nginx/nginx.conf:ro
      - ./nginx/ssl:/etc/nginx/ssl:ro
      - static-files:/var/www/static:ro
    depends_on:
      - frontend
      - backend
      - avatar-service
    networks:
      - agent-network
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "wget", "--spider", "-q", "http://localhost/health"]
      interval: 30s
      timeout: 10s
      retries: 3

  # ========================================
  # Frontend (Next.js)
  # ========================================
  frontend:
    build:
      context: ./frontend
      dockerfile: Dockerfile
    container_name: ai-consultant-frontend
    environment:
      - NEXT_PUBLIC_API_URL=https://localhost/api
      - NEXT_PUBLIC_WS_URL=wss://localhost/ws
      - NEXT_PUBLIC_AVATAR_URL=https://localhost/avatar
    depends_on:
      - backend
    networks:
      - agent-network
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "wget", "--spider", "-q", "http://localhost:3000"]
      interval: 30s
      timeout: 10s
      retries: 3

  # ========================================
  # Backend API (FastAPI)
  # ========================================
  backend:
    build:
      context: ./backend
      dockerfile: Dockerfile
    container_name: ai-consultant-backend
    environment:
      - DEBUG=false
      - LLM_SERVICE_URL=http://llm-service:8004
      - STT_SERVICE_URL=http://stt-service:8002
      - TTS_SERVICE_URL=http://tts-service:8003
      - AVATAR_SERVICE_URL=http://avatar-service:8001
      - VECTOR_DB_URL=http://chromadb:8000
      - REDIS_URL=redis://redis:6379/0
      - POSTGRES_URL=postgresql://consultant:password@postgres:5432/consultant
      - JWT_SECRET=${JWT_SECRET}
    depends_on:
      redis:
        condition: service_healthy
      postgres:
        condition: service_healthy
      llm-service:
        condition: service_started
      chromadb:
        condition: service_started
    networks:
      - agent-network
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 30s
      timeout: 10s
      retries: 3
    deploy:
      resources:
        limits:
          memory: 4G
        reservations:
          memory: 2G

  # ========================================
  # A2A Orchestrator Agent
  # ========================================
  orchestrator:
    build:
      context: ./backend
      dockerfile: Dockerfile
    container_name: ai-consultant-orchestrator
    command: ["python", "-m", "agents.orchestrator"]
    environment:
      - AGENT_NAME=orchestrator
      - AGENT_PORT=8000
      - OLLAMA_URL=http://llm-service:8004
      - FAQ_AGENT_URL=http://faq-agent:8101
      - ADMISSION_AGENT_URL=http://admission-agent:8102
      - FACULTY_AGENT_URL=http://faculty-agent:8103
      - CAREER_AGENT_URL=http://career-agent:8104
      - DOCUMENTS_AGENT_URL=http://documents-agent:8105
      - VECTOR_DB_URL=http://chromadb:8000
    depends_on:
      - llm-service
      - chromadb
      - faq-agent
      - admission-agent
      - faculty-agent
      - career-agent
      - documents-agent
    networks:
      - agent-network
    restart: unless-stopped
    deploy:
      replicas: 2
      resources:
        limits:
          memory: 2G

  # ========================================
  # A2A Specialist Agents
  # ========================================
  faq-agent:
    build:
      context: ./agents-service
      dockerfile: Dockerfile.agent
      args:
        AGENT_NAME: faq
    container_name: ai-consultant-faq-agent
    command: ["python", "-m", "uvicorn", "agents.faq.main:app", "--host", "0.0.0.0", "--port", "8101"]
    environment:
      - AGENT_NAME=faq-agent
      - AGENT_PORT=8101
      - OLLAMA_URL=http://llm-service:8004
      - VECTOR_DB_URL=http://chromadb:8000
    depends_on:
      - llm-service
      - chromadb
    networks:
      - agent-network
    restart: unless-stopped
    deploy:
      replicas: 2
      resources:
        limits:
          memory: 1G

  admission-agent:
    build:
      context: ./agents-service
      dockerfile: Dockerfile.agent
      args:
        AGENT_NAME: admission
    container_name: ai-consultant-admission-agent
    command: ["python", "-m", "uvicorn", "agents.admission.main:app", "--host", "0.0.0.0", "--port", "8102"]
    environment:
      - AGENT_NAME=admission-agent
      - AGENT_PORT=8102
      - OLLAMA_URL=http://llm-service:8004
      - VECTOR_DB_URL=http://chromadb:8000
      - POSTGRES_URL=postgresql://consultant:password@postgres:5432/consultant
    depends_on:
      - llm-service
      - chromadb
      - postgres
    networks:
      - agent-network
    restart: unless-stopped
    deploy:
      replicas: 2
      resources:
        limits:
          memory: 1G

  faculty-agent:
    build:
      context: ./agents-service
      dockerfile: Dockerfile.agent
      args:
        AGENT_NAME: faculty
    container_name: ai-consultant-faculty-agent
    command: ["python", "-m", "uvicorn", "agents.faculty.main:app", "--host", "0.0.0.0", "--port", "8103"]
    environment:
      - AGENT_NAME=faculty-agent
      - AGENT_PORT=8103
      - OLLAMA_URL=http://llm-service:8004
      - VECTOR_DB_URL=http://chromadb:8000
      - POSTGRES_URL=postgresql://consultant:password@postgres:5432/consultant
    depends_on:
      - llm-service
      - chromadb
      - postgres
    networks:
      - agent-network
    restart: unless-stopped
    deploy:
      replicas: 2
      resources:
        limits:
          memory: 1G

  career-agent:
    build:
      context: ./agents-service
      dockerfile: Dockerfile.agent
      args:
        AGENT_NAME: career
    container_name: ai-consultant-career-agent
    command: ["python", "-m", "uvicorn", "agents.career.main:app", "--host", "0.0.0.0", "--port", "8104"]
    environment:
      - AGENT_NAME=career-agent
      - AGENT_PORT=8104
      - OLLAMA_URL=http://llm-service:8004
      - VECTOR_DB_URL=http://chromadb:8000
    depends_on:
      - llm-service
      - chromadb
    networks:
      - agent-network
    restart: unless-stopped
    deploy:
      replicas: 2
      resources:
        limits:
          memory: 1G

  documents-agent:
    build:
      context: ./agents-service
      dockerfile: Dockerfile.agent
      args:
        AGENT_NAME: documents
    container_name: ai-consultant-documents-agent
    command: ["python", "-m", "uvicorn", "agents.documents.main:app", "--host", "0.0.0.0", "--port", "8105"]
    environment:
      - AGENT_NAME=documents-agent
      - AGENT_PORT=8105
      - OLLAMA_URL=http://llm-service:8004
      - VECTOR_DB_URL=http://chromadb:8000
    depends_on:
      - llm-service
      - chromadb
    networks:
      - agent-network
    restart: unless-stopped
    deploy:
      replicas: 2
      resources:
        limits:
          memory: 1G

  # ========================================
  # LLM Service (Ollama)
  # ========================================
  llm-service:
    build:
      context: ./llm-service
      dockerfile: Dockerfile
    container_name: ai-consultant-llm
    runtime: nvidia
    environment:
      - NVIDIA_VISIBLE_DEVICES=all
      - CUDA_VISIBLE_DEVICES=0
      - OLLAMA_KEEP_ALIVE=24h
      - OLLAMA_NUM_PARALLEL=4
      - OLLAMA_MAX_LOADED_MODELS=2
    volumes:
      - ollama-data:/root/.ollama
    ports:
      - "11434:11434"
      - "8004:8004"
    networks:
      - agent-network
    restart: unless-stopped
    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              count: 1
              capabilities: [gpu]

  # ========================================
  # STT Service (Faster-Whisper)
  # ========================================
  stt-service:
    build:
      context: ./stt-service
      dockerfile: Dockerfile
    container_name: ai-consultant-stt
    runtime: nvidia
    environment:
      - NVIDIA_VISIBLE_DEVICES=all
      - WHISPER_MODEL=large-v3
      - DEVICE=cuda
      - COMPUTE_TYPE=float16
      - LANGUAGE=uk
    volumes:
      - whisper-data:/app/models
    ports:
      - "8002:8002"
    networks:
      - agent-network
    restart: unless-stopped
    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              count: 1
              capabilities: [gpu]

  # ========================================
  # TTS Service (Silero)
  # ========================================
  tts-service:
    build:
      context: ./tts-service
      dockerfile: Dockerfile
    container_name: ai-consultant-tts
    environment:
      - LANGUAGE=uk
      - DEFAULT_SPEAKER=mykyta
      - DEVICE=cpu
      - SAMPLE_RATE=48000
    ports:
      - "8003:8003"
    networks:
      - agent-network
    restart: unless-stopped

  # ========================================
  # Avatar Service (LivePortrait)
  # ========================================
  avatar-service:
    build:
      context: ./avatar-service
      dockerfile: Dockerfile
    container_name: ai-consultant-avatar
    runtime: nvidia
    environment:
      - NVIDIA_VISIBLE_DEVICES=all
      - MODELS_DIR=/app/models
      - AVATAR_IMAGE_PATH=/app/assets/avatar.jpg
      - DEVICE=cuda
    volumes:
      - avatar-models:/app/models
      - ./avatar-service/assets:/app/assets:ro
    ports:
      - "8001:8001"
    networks:
      - agent-network
    restart: unless-stopped
    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              count: 1
              capabilities: [gpu]

  # ========================================
  # Vector Database (ChromaDB)
  # ========================================
  chromadb:
    image: chromadb/chroma:latest
    container_name: ai-consultant-chromadb
    environment:
      - ANONYMIZED_TELEMETRY=False
      - ALLOW_RESET=True
      - PERSIST_DIRECTORY=/chroma/chroma-data
    volumes:
      - chromadb-data:/chroma/chroma-data
    ports:
      - "8006:8000"
    networks:
      - agent-network
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/api/v1/heartbeat"]
      interval: 30s
      timeout: 10s
      retries: 3

  # ========================================
  # PostgreSQL
  # ========================================
  postgres:
    image: postgres:15-alpine
    container_name: ai-consultant-postgres
    environment:
      - POSTGRES_DB=consultant
      - POSTGRES_USER=consultant
      - POSTGRES_PASSWORD=${POSTGRES_PASSWORD}
      - POSTGRES_INITDB_ARGS=--encoding=UTF8
    volumes:
      - postgres-data:/var/lib/postgresql/data
      - ./scripts/init_db.sql:/docker-entrypoint-initdb.d/init.sql:ro
    ports:
      - "5432:5432"
    networks:
      - agent-network
    restart: unless-stopped
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U consultant"]
      interval: 10s
      timeout: 5s
      retries: 5

  # ========================================
  # Redis
  # ========================================
  redis:
    image: redis:7-alpine
    container_name: ai-consultant-redis
    command: redis-server --maxmemory 2gb --maxmemory-policy allkeys-lru
    volumes:
      - redis-data:/data
    ports:
      - "6379:6379"
    networks:
      - agent-network
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 10s
      timeout: 5s
      retries: 3

  # ========================================
  # Monitoring - Prometheus
  # ========================================
  prometheus:
    image: prom/prometheus:latest
    container_name: ai-consultant-prometheus
    volumes:
      - ./monitoring/prometheus.yml:/etc/prometheus/prometheus.yml:ro
      - prometheus-data:/prometheus
    ports:
      - "9090:9090"
    networks:
      - agent-network
    restart: unless-stopped

  # ========================================
  # Monitoring - Grafana
  # ========================================
  grafana:
    image: grafana/grafana:latest
    container_name: ai-consultant-grafana
    environment:
      - GF_SECURITY_ADMIN_PASSWORD=${GRAFANA_PASSWORD}
    volumes:
      - grafana-data:/var/lib/grafana
      - ./monitoring/grafana:/etc/grafana/provisioning:ro
    ports:
      - "3001:3000"
    networks:
      - agent-network
    restart: unless-stopped

# ============================================
# Additional Volumes
# ============================================
volumes:
  prometheus-data:
    name: prometheus-data
  grafana-data:
    name: grafana-data
```

---

## 🌐 Networking

### nginx.conf

```nginx
# nginx/nginx.conf
events {
    worker_connections 1024;
}

http {
    # Basic settings
    sendfile on;
    tcp_nopush on;
    tcp_nodelay on;
    keepalive_timeout 65;
    types_hash_max_size 2048;
    server_tokens off;

    # Logging
    log_format main '$remote_addr - $remote_user [$time_local] '
                    '"$request" $status $body_bytes_sent '
                    '"$http_referer" "$http_user_agent" '
                    'rt=$request_time uct="$upstream_connect_time" '
                    'urt="$upstream_response_time"';
    access_log /var/log/nginx/access.log main;

    # Gzip
    gzip on;
    gzip_vary on;
    gzip_min_length 1024;
    gzip_types text/plain text/css text/xml text/javascript 
               application/json application/javascript application/xml+rss;

    # Rate limiting
    limit_req_zone $binary_remote_addr zone=api_limit:10m rate=60r/m;

    # Upstreams
    upstream frontend {
        server frontend:3000;
    }

    upstream backend {
        server backend:8000;
    }

    upstream avatar {
        server avatar-service:8001;
    }

    upstream stt {
        server stt-service:8002;
    }

    upstream tts {
        server tts-service:8003;
    }

    # HTTP to HTTPS redirect
    server {
        listen 80;
        server_name _;
        return 301 https://$host$request_uri;
    }

    # Main HTTPS server
    server {
        listen 443 ssl http2;
        server_name _;

        # SSL configuration
        ssl_certificate /etc/nginx/ssl/cert.pem;
        ssl_certificate_key /etc/nginx/ssl/key.pem;
        ssl_protocols TLSv1.2 TLSv1.3;
        ssl_ciphers HIGH:!aNULL:!MD5;
        ssl_prefer_server_ciphers on;

        # Security headers
        add_header X-Frame-Options "SAMEORIGIN" always;
        add_header X-Content-Type-Options "nosniff" always;
        add_header X-XSS-Protection "1; mode=block" always;
        add_header Referrer-Policy "no-referrer-when-downgrade" always;

        # Max body size
        client_max_body_size 50M;

        # Frontend
        location / {
            proxy_pass http://frontend;
            proxy_http_version 1.1;
            proxy_set_header Upgrade $http_upgrade;
            proxy_set_header Connection 'upgrade';
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
            proxy_set_header X-Forwarded-Proto $scheme;
            proxy_cache_bypass $http_upgrade;
        }

        # API
        location /api/ {
            limit_req zone=api_limit burst=20 nodelay;
            proxy_pass http://backend;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
            proxy_set_header X-Forwarded-Proto $scheme;
            proxy_read_timeout 60s;
        }

        # WebSocket
        location /ws/ {
            proxy_pass http://backend;
            proxy_http_version 1.1;
            proxy_set_header Upgrade $http_upgrade;
            proxy_set_header Connection "upgrade";
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_read_timeout 86400;
        }

        # Avatar service
        location /avatar/ {
            proxy_pass http://avatar;
            proxy_http_version 1.1;
            proxy_set_header Upgrade $http_upgrade;
            proxy_set_header Connection "upgrade";
            proxy_set_header Host $host;
            proxy_read_timeout 86400;
        }

        # Health check
        location /health {
            access_log off;
            return 200 "OK\n";
            add_header Content-Type text/plain;
        }
    }
}
```

### SSL Self-signed (для dev)

```bash
#!/bin/bash
# scripts/generate_ssl.sh
mkdir -p nginx/ssl
openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
    -keyout nginx/ssl/key.pem \
    -out nginx/ssl/cert.pem \
    -subj "/C=UA/ST=Kyiv/L=Kyiv/O=University/OU=IT/CN=localhost"
```

---

## 💾 Volumes та Storage

### Структура Persistent Volumes

```
Docker Volumes (Persistent):
├── ollama-data          → /root/.ollama
│   ├── models/          → Llama 3.1 8B, Mistral, etc.
│   └── blobs/
│
├── whisper-data         → /app/models
│   └── large-v3/
│
├── chromadb-data        → /chroma/chroma-chroma
│   └── university_faq/
│
├── postgres-data        → /var/lib/postgresql/data
│   └── consultant/
│
├── redis-data           → /data
│   └── dump.rdb
│
├── avatar-models        → /app/models
│   ├── appearance_feature_extractor.safetensors
│   ├── motion_extractor.safetensors
│   └── ...
│
├── knowledge-data       → /app/knowledge
│   ├── faculties/
│   ├── admission/
│   └── ...
│
└── static-files         → /var/www/static
    └── avatars/
```

### Backup Strategy

```bash
#!/bin/bash
# scripts/backup.sh
BACKUP_DIR="/backups/ai-consultant/$(date +%Y%m%d_%H%M%S)"
mkdir -p $BACKUP_DIR

echo "Backing up volumes..."

# Backup critical data
docker run --rm \
    -v ollama-data:/source:ro \
    -v $BACKUP_DIR:/backup \
    alpine tar czf /backup/ollama-data.tar.gz -C /source .

docker run --rm \
    -v chromadb-data:/source:ro \
    -v $BACKUP_DIR:/backup \
    alpine tar czf /backup/chromadb-data.tar.gz -C /source .

docker run --rm \
    -v postgres-data:/source:ro \
    -v $BACKUP_DIR:/backup \
    alpine tar czf /backup/postgres-data.tar.gz -C /source .

# Knowledge base markdown
docker run --rm \
    -v knowledge-data:/source:ro \
    -v $BACKUP_DIR:/backup \
    alpine tar czf /backup/knowledge-data.tar.gz -C /source .

echo "Backup completed: $BACKUP_DIR"
```

---

## 🎮 GPU Configuration

### GPU Sharing Strategy

Оскільки маємо 16GB VRAM, розподіляємо:

| Service | VRAM | Priority | Concurrent |
|---------|------|----------|------------|
| Ollama (Llama 3.1 8B Q5) | 6GB | High | Yes |
| LivePortrait | 4GB | High | Yes |
| Faster-Whisper large-v3 | 3GB | Medium | Yes |
| BGE-M3 | 2GB | Low | Yes |
| **Total** | **15GB** | - | - |

### GPU Resource Limits

```yaml
# Docker Compose з GPU constraints
deploy:
  resources:
    reservations:
      devices:
        - driver: nvidia
          count: 1
          capabilities: [gpu]
    limits:
      memory: 8G  # Container RAM
```

### NVIDIA Runtime

```bash
# Використовуємо nvidia runtime
# Встановлений через nvidia-container-toolkit
# Автоматично активується через runtime: nvidia в docker-compose
```

---

## 🔑 Environment Variables

### .env файл

```bash
# .env (приклад - НЕ комітити в git!)

# ========================================
# General
# ========================================
APP_NAME=AI Avatar Consultant
ENVIRONMENT=production
DEBUG=false
LOG_LEVEL=INFO

# ========================================
# Database
# ========================================
POSTGRES_PASSWORD=your_secure_password_here_change_me
POSTGRES_USER=consultant
POSTGRES_DB=consultant

# ========================================
# Redis
# ========================================
REDIS_PASSWORD=
REDIS_URL=redis://redis:6379/0

# ========================================
# Security
# ========================================
JWT_SECRET=your_jwt_secret_minimum_32_characters_long_change_me
SESSION_SECRET=another_secret_for_session_encryption

# ========================================
# LLM
# ========================================
OLLAMA_URL=http://llm-service:8004
DEFAULT_MODEL=llama3.1:8b-instruct-q5_K_M

# ========================================
# Services
# ========================================
STT_SERVICE_URL=http://stt-service:8002
TTS_SERVICE_URL=http://tts-service:8003
AVATAR_SERVICE_URL=http://avatar-service:8001
VECTOR_DB_URL=http://chromadb:8000

# ========================================
# Monitoring
# ========================================
GRAFANA_PASSWORD=your_grafana_password

# ========================================
# Frontend
# ========================================
NEXT_PUBLIC_API_URL=https://localhost/api
NEXT_PUBLIC_WS_URL=wss://localhost/ws
NEXT_PUBLIC_AVATAR_URL=https://localhost/avatar
```

### .env.example (комітити в git!)

```bash
# Copy to .env and fill in values

# Database
POSTGRES_PASSWORD=changeme
POSTGRES_USER=consultant
POSTGRES_DB=consultant

# Security
JWT_SECRET=changeme_minimum_32_characters

# Monitoring
GRAFANA_PASSWORD=changeme

# LLM
DEFAULT_MODEL=llama3.1:8b-instruct-q5_K_M
```

---

## 🛠️ Scripts та Automation

### Makefile

```makefile
# Makefile

.PHONY: help build up down restart logs status clean pull-models init-db init-kb backup restore

help: ## Показати допомогу
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

build: ## Зібрати всі Docker images
	docker compose build

up: ## Запустити всі сервіси
	docker compose up -d
	@echo "Waiting for services to start..."
	@sleep 30
	@make status

down: ## Зупинити всі сервіси
	docker compose down

restart: ## Перезапустити всі сервіси
	docker compose restart

logs: ## Показати логи
	docker compose logs -f

status: ## Показати статус сервісів
	@echo "=== Service Status ==="
	@docker compose ps
	@echo ""
	@echo "=== Health Checks ==="
	@curl -s http://localhost/health || echo "Backend: DOWN"
	@curl -s http://localhost:11434/api/tags > /dev/null && echo "LLM: UP" || echo "LLM: DOWN"

pull-models: ## Завантажити AI моделі
	@echo "Pulling Llama 3.1 8B..."
	@docker compose exec llm-service ollama pull llama3.1:8b-instruct-q5_K_M
	@echo "Models pulled successfully!"

init-db: ## Ініціалізувати PostgreSQL
	@docker compose exec postgres psql -U consultant -d consultant -f /docker-entrypoint-initdb.d/init.sql

init-kb: ## Ініціалізувати Knowledge Base
	@echo "Initializing knowledge base..."
	@docker compose exec backend python -m knowledge.ingestion
	@echo "Knowledge base initialized!"

clean: ## Видалити все (ОБЕРЕЖНО!)
	@echo "This will remove all containers, networks, and volumes!"
	@read -p "Are you sure? [y/N] " -n 1 -r; \
	if [[ $$REPLY =~ ^[Yy]$$ ]]; then \
		docker compose down -v; \
		docker system prune -af; \
	fi

backup: ## Зробити backup
	@bash scripts/backup.sh

restore: ## Відновити з backup
	@bash scripts/restore.sh

shell-backend: ## Shell в backend container
	docker compose exec backend /bin/bash

shell-llm: ## Shell в LLM container
	docker compose exec llm-service /bin/bash

gpu-status: ## Показати GPU статус
	@nvidia-smi

test: ## Запустити тести
	docker compose exec backend pytest

dev: ## Запустити в dev mode
	DEBUG=true docker compose up

prod: ## Запустити в production
	docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d
```

### scripts/setup.sh

```bash
#!/bin/bash
# scripts/setup.sh - Початкове налаштування проекту

set -e

echo "======================================"
echo "  AI Avatar Consultant - Setup"
echo "======================================"
echo ""

# 1. Перевірити залежності
echo "1️⃣  Checking dependencies..."

if ! command -v docker &> /dev/null; then
    echo "❌ Docker not found. Installing..."
    curl -fsSL https://get.docker.com -o get-docker.sh
    sudo sh get-docker.sh
fi

if ! command -v docker compose &> /dev/null; then
    echo "❌ Docker Compose not found"
    exit 1
fi

if ! command -v nvidia-smi &> /dev/null; then
    echo "⚠️  nvidia-smi not found. GPU will not be used."
fi

# 2. Створити .env файл
if [ ! -f .env ]; then
    echo "2️⃣  Creating .env file..."
    cp .env.example .env
    echo "⚠️  Please edit .env and set secure passwords!"
fi

# 3. Створити SSL сертифікати
echo "3️⃣  Generating SSL certificates..."
mkdir -p nginx/ssl
if [ ! -f nginx/ssl/cert.pem ]; then
    openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
        -keyout nginx/ssl/key.pem \
        -out nginx/ssl/cert.pem \
        -subj "/C=UA/ST=Kyiv/L=Kyiv/O=University/OU=IT/CN=localhost"
    echo "✅ SSL certificates generated"
fi

# 4. Створити директорії
echo "4️⃣  Creating directories..."
mkdir -p logs data backups
mkdir -p avatar-service/assets
mkdir -p avatar-service/models
mkdir -p monitoring/grafana/dashboards

# 5. Зібрати Docker images
echo "5️⃣  Building Docker images..."
docker compose build

# 6. Запустити сервіси
echo "6️⃣  Starting services..."
docker compose up -d

# 7. Зачекати
echo "7️⃣  Waiting for services to be ready..."
sleep 30

# 8. Завантажити моделі
echo "8️⃣  Pulling AI models..."
make pull-models

# 9. Ініціалізувати DB
echo "9️⃣  Initializing database..."
make init-db

# 10. Ініціалізувати Knowledge Base
echo "🔟  Initializing knowledge base..."
make init-kb

echo ""
echo "======================================"
echo "  ✅ Setup Complete!"
echo "======================================"
echo ""
echo "Services available at:"
echo "  Frontend:  http://localhost"
echo "  Backend:   http://localhost/api"
echo "  Grafana:   http://localhost:3001"
echo "  Prometheus: http://localhost:9090"
echo ""
echo "Default credentials:"
echo "  Grafana: admin / (check .env GRAFANA_PASSWORD)"
echo ""
```

### scripts/init_db.sql

```sql
-- scripts/init_db.sql

-- Faculties
CREATE TABLE IF NOT EXISTS faculties (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    short_name VARCHAR(50),
    dean_name VARCHAR(255),
    phone VARCHAR(20),
    email VARCHAR(100),
    description TEXT,
    website VARCHAR(255),
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- Specialties
CREATE TABLE IF NOT EXISTS specialties (
    id SERIAL PRIMARY KEY,
    code VARCHAR(20) UNIQUE NOT NULL,
    name VARCHAR(255) NOT NULL,
    faculty_id INTEGER REFERENCES faculties(id),
    degree_level VARCHAR(20),
    duration_years INTEGER,
    description TEXT,
    passing_score_2025 NUMERIC(5,2),
    passing_score_2024 NUMERIC(5,2),
    is_active BOOLEAN DEFAULT TRUE
);

-- Subjects
CREATE TABLE IF NOT EXISTS subjects (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    is_required BOOLEAN DEFAULT TRUE
);

-- Specialty-Subjects
CREATE TABLE IF NOT EXISTS specialty_subjects (
    specialty_id INTEGER REFERENCES specialties(id),
    subject_id INTEGER REFERENCES subjects(id),
    coefficient NUMERIC(3,2),
    PRIMARY KEY (specialty_id, subject_id)
);

-- Admission Rules
CREATE TABLE IF NOT EXISTS admission_rules (
    id SERIAL PRIMARY KEY,
    year INTEGER NOT NULL,
    rule_type VARCHAR(50),
    content TEXT NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    effective_date DATE,
    expiry_date DATE
);

-- Contacts
CREATE TABLE IF NOT EXISTS contacts (
    id SERIAL PRIMARY KEY,
    type VARCHAR(50),
    value VARCHAR(255),
    description TEXT,
    is_primary BOOLEAN DEFAULT FALSE
);

-- Indexes
CREATE INDEX idx_specialties_faculty ON specialties(faculty_id);
CREATE INDEX idx_specialties_active ON specialties(is_active);
CREATE INDEX idx_admission_rules_year ON admission_rules(year);
CREATE INDEX idx_admission_rules_active ON admission_rules(is_active);

-- Seed data
INSERT INTO faculties (name, short_name, dean_name, phone, email, description) VALUES
('Факультет інформатики', 'ФІ', 'Петренко І.О.', '+380441234567', 'cs@univ.ua', 'Провідний факультет з підготовки IT-спеціалістів'),
('Факультет економіки', 'ФЕ', 'Сидоренко М.В.', '+380441234568', 'econ@univ.ua', 'Економічна освіта та бізнес'),
('Факультет права', 'ФП', 'Коваленко О.П.', '+380441234569', 'law@univ.ua', 'Юридична освіта'),
('Факультет фізики', 'ФФ', 'Іваненко В.С.', '+380441234570', 'phys@univ.ua', 'Фізика та природничі науки');

INSERT INTO specialties (code, name, faculty_id, degree_level, duration_years, passing_score_2025) VALUES
('121', 'Інженерія програмного забезпечення', 1, 'bachelor', 4, 175.5),
('122', 'Комп''ютерні науки', 1, 'bachelor', 4, 180.0),
('123', 'Комп''ютерна інженерія', 1, 'bachelor', 4, 170.2),
('125', 'Кібербезпека', 1, 'bachelor', 4, 178.3),
('051', 'Економіка', 2, 'bachelor', 4, 165.0),
('071', 'Облік і оподаткування', 2, 'bachelor', 4, 160.0);

INSERT INTO subjects (name, is_required) VALUES
('Українська мова', true),
('Математика', true),
('Історія України', true),
('Англійська мова', false),
('Фізика', false),
('Хімія', false),
('Біологія', false),
('Географія', false);

INSERT INTO admission_rules (year, rule_type, content) VALUES
(2026, 'deadline', 'Прийом документів: 1-25 липня 2026'),
(2026, 'requirement', 'Мінімальний бал НМТ: 100 з кожного предмету'),
(2026, 'quota', 'Пільгова категорія: 10% місць'),
(2026, 'benefit', 'Сільський коефіцієнт: 1.02');
```

---

## 📊 Monitoring Configuration

### monitoring/prometheus.yml

```yaml
# monitoring/prometheus.yml
global:
  scrape_interval: 15s
  evaluation_interval: 15s

scrape_configs:
  - job_name: 'prometheus'
    static_configs:
      - targets: ['localhost:9090']

  - job_name: 'backend'
    static_configs:
      - targets: ['backend:8000']
    metrics_path: /metrics

  - job_name: 'llm-service'
    static_configs:
      - targets: ['llm-service:8004']
    metrics_path: /metrics

  - job_name: 'stt-service'
    static_configs:
      - targets: ['stt-service:8002']
    metrics_path: /metrics

  - job_name: 'tts-service'
    static_configs:
      - targets: ['tts-service:8003']
    metrics_path: /metrics

  - job_name: 'avatar-service'
    static_configs:
      - targets: ['avatar-service:8001']
    metrics_path: /metrics

  - job_name: 'orchestrator'
    static_configs:
      - targets: ['orchestrator:8000']
    metrics_path: /metrics

  - job_name: 'faq-agent'
    static_configs:
      - targets: ['faq-agent:8101']
    metrics_path: /metrics

  - job_name: 'admission-agent'
    static_configs:
      - targets: ['admission-agent:8102']
    metrics_path: /metrics

  - job_name: 'node'
    static_configs:
      - targets: ['node-exporter:9100']

  - job_name: 'gpu'
    static_configs:
      - targets: ['gpu-exporter:9835']
```

### monitoring/grafana/dashboards/main.json

```json
{
  "dashboard": {
    "title": "AI Avatar Consultant - Overview",
    "panels": [
      {
        "title": "Active Sessions",
        "type": "graph",
        "targets": [
          {
            "expr": "active_sessions"
          }
        ]
      },
      {
        "title": "LLM Latency (p95)",
        "type": "graph",
        "targets": [
          {
            "expr": "histogram_quantile(0.95, llm_request_duration_seconds)"
          }
        ]
      },
      {
        "title": "GPU Usage",
        "type": "graph",
        "targets": [
          {
            "expr": "nvidia_gpu_utilization"
          }
        ]
      }
    ]
  }
}
```

---

## 🚀 Deployment

### Production Deployment

```bash
# 1. Clone repository
git clone <repo-url> ai-avatar-consultant
cd ai-avatar-consultant

# 2. Configure environment
cp .env.example .env
nano .env  # Edit passwords and secrets

# 3. Run setup
make setup

# OR manually:
make build
make up
make pull-models
make init-db
make init-kb

# 4. Verify
make status
curl http://localhost/health

# 5. Open in browser
open http://localhost
```

### Auto-start on Boot

```bash
# /etc/systemd/system/ai-consultant.service
[Unit]
Description=AI Avatar Consultant
Requires=docker.service
After=docker.service

[Service]
Type=oneshot
RemainAfterExit=yes
WorkingDirectory=/opt/ai-avatar-consultant
ExecStart=/usr/bin/docker compose up -d
ExecStop=/usr/bin/docker compose down
TimeoutStartSec=0

[Install]
WantedBy=multi-user.target
```

```bash
# Активувати
sudo systemctl enable ai-consultant
sudo systemctl start ai-consultant
```

---

## 🔧 Troubleshooting

### Типові Проблеми

#### 1. GPU не працює в Docker

```bash
# Перевірити NVIDIA runtime
docker info | grep -i runtime

# Має бути: nvidia в списку runtimes

# Якщо немає:
sudo nvidia-ctk runtime configure --runtime=docker
sudo systemctl restart docker

# Тестувати
docker run --rm --gpus all nvidia/cuda:12.1.1-base-ubuntu22.04 nvidia-smi
```

#### 2. Out of Memory (OOM)

```bash
# Перевірити використання пам'яті
docker stats

# Збільшити memory limit
# В docker-compose.yml додати:
deploy:
  resources:
    limits:
      memory: 16G
```

#### 3. Models not loading

```bash
# Перевірити чи моделі завантажені
docker compose exec llm-service ollama list

# Якщо порожньо:
make pull-models

# Перевірити volume
docker volume inspect ollama-data
```

#### 4. ChromaDB connection issues

```bash
# Перевірити health
curl http://localhost:8006/api/v1/heartbeat

# Якщо не працює, пересоздати:
docker compose restart chromadb
docker volume rm chromadb-data
make init-kb
```

#### 5. WebRTC не працює

```bash
# Перевірити STUN/TURN
# В браузері відкрити:
chrome://webrtc-internals

# Перевірити firewall:
sudo ufw allow 8001/tcp
sudo ufw allow 10000:20000/udp  # WebRTC media ports
```

### Корисні Команди

```bash
# Подивитися логи конкретного сервісу
docker compose logs -f backend

# Зайти в контейнер
docker compose exec backend bash

# Перезапустити один сервіс
docker compose restart llm-service

# Видалити все і почати заново
make clean
make setup

# Подивитися використання ресурсів
docker stats

# Подивитися мережу
docker network inspect ai-consultant-network
```

---

## 📋 TODO

- [ ] Kubernetes manifests (для production scale)
- [ ] CI/CD pipeline
- [ ] Auto-scaling
- [ ] Multi-region deployment
- [ ] Disaster recovery plan
- [ ] Security audit
- [ ] Performance tuning
- [ ] Documentation site

---

**Версія**: 1.0  
**Статус**: ✅ Готово до реалізації
