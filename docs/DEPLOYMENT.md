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

## Security decisions (P7-S1, 2026-09)

- **CORS lockdown:** server `.env` pins `CORS_ORIGINS` to localhost + 31.128.183.2
  (http/https). Previous `["*"]` with `allow_credentials=True` is rejected by
  browsers for credentialed requests; same-origin via nginx proxy is the norm.
- **Rate limiting: nginx layer.** `api_limit` 60r/m (burst 20) on `/api/`,
  `general_limit` 120r/m (burst 40) on `/`, generous burst 100 on `/ws/`
  (reconnect storms only) — mirrored on :80 and :443. Verified: burst of 70
  API calls -> ~20x200 + 503 rest.
- **Backend has NO app-level limiter** (`get_rate_limit_key` helper exists but is
  unused; no slowapi). Acceptable while nginx is the single entrypoint; revisit
  if backends get exposed directly.
- **TrustedHostMiddleware stays DISABLED.** It rejects `Host` with port (breaks
  WS upgrades through nginx); nginx `server_name _` is the host boundary.
  Revisit with real domain + Let's Encrypt (P8-S3).

## Secrets audit (P7-S2, 2026-09)

Inventory (all locals verified):
- Real `.env` files are gitignored; only `.env.example` placeholders are tracked. OK.
- Server `/opt/ai-consultant/.env` perms were 664 -> fixed to 600.
- Secret lengths on server: JWT 64, Postgres 64, Redis 64, internal token 64. OK.
  GRAFANA_PASSWORD is 10 chars -> rotate to 24+ (internal port only, low urgency).
- Hardcoded internal token removed from `docker-compose.yml` (2 spots) -> now
  `${...:?must be set}` fail-fast. Nginx still carries the token twice
  (`proxy_set_header X-Internal-Token`) because the static mount cannot expand
  env vars; frontend bakes `NEXT_PUBLIC_*` at build time.
- Weak guessable defaults remain in tracked compose: `TURN_CREDENTIAL`,
  `REDIS_PASSWORD:-changeme`, `GRAFANA_PASSWORD:-admin`. Server `.env` overrides
  all of them; fresh clones must set real values (fail-fast covers the token).
- GitHub PAT embedded in server git remote URL: rotation DECLINED by owner
  (2026-09). Revisit: revoke at github.com/settings/tokens, switch remote to SSH.

Rotation procedure (internal token, when approved):
1. `NEW=$(openssl rand -hex 32)`; set `INTERNAL_SERVICE_TOKEN` + 
   `NEXT_PUBLIC_INTERNAL_TOKEN` in server `.env`.
2. `sed -i s/OLD/NEW/ nginx/nginx.conf` (2 spots) + `docker exec nginx nginx -s reload`.
3. `docker compose build frontend` (baked var) + `up -d frontend`.
4. `docker compose up -d backend orchestrator faq-agent admission-agent
   faculty-agent career-agent documents-agent avatar-service` (env consumers).
5. Verify: WS chat E2E + `curl` avatar with new token + old token rejected.
