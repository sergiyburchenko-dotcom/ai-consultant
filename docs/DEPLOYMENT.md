# Pre-deployment checklist

## Server
- [ ] Ubuntu 22.04+ installed
- [ ] 32GB+ RAM available
- [ ] 100GB+ free disk
- [ ] NVIDIA GPU with 16GB+ VRAM (for avatar+LLM)
- [ ] Docker 24+ installed
- [ ] docker-compose v2+ installed
- [ ] nvidia-container-toolkit installed (if GPU)

## Network
- [ ] Ports 80, 443, 3000, 8000-8005, 8101-8105, 9090, 3001 open
- [ ] Domain name configured (DNS A record → server IP)
- [ ] SSL certificate (Let's Encrypt or self-signed for dev)

## Environment
- [ ] `.env` file created from `.env.example`
- [ ] `POSTGRES_PASSWORD` set (use `openssl rand -hex 16`)
- [ ] `JWT_SECRET` set (use `openssl rand -hex 32`)
- [ ] `INTERNAL_SERVICE_TOKEN` set
- [ ] `GRAFANA_PASSWORD` set

## Pre-flight
```bash
# Verify all checks
make deploy-check

# Check GPU
nvidia-smi

# Check disk
df -h /

# Check memory
free -h
```

## Build & start
```bash
make build
make up

# Watch startup
make status
```

## Post-deployment
- [ ] All services show "healthy" in `make health`
- [ ] Frontend loads at http://your-domain.com
- [ ] API docs accessible at /docs
- [ ] Grafana shows metrics
- [ ] Test chat: send a message, get response
- [ ] Test voice: speak into mic, get transcription
- [ ] Test avatar: see avatar animate during speech
- [ ] Test routing: ask "як вступити?" → admission agent

## Rollback
```bash
# Stop everything
make down

# Restore from backup
make restore FILE=backups/latest.tar.gz

# Or rollback to previous version
git checkout v0.9.0
make build && make up
```

## Monitoring
- Grafana: http://your-domain.com:3001
- Prometheus: http://your-domain.com:9090
- Logs: `make logs SERVICE=orchestrator`

## Backups
Schedule daily: `make backup` (or set up cron)
