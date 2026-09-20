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

## Scaling decision (P7-S3, 2026-09): single-instance + recipe

Verdict: production runs single-instance per service. Scale-out is designed
but NOT enabled (no `replicas:` in compose). Blockers inventory:
- Backend `ConnectionManager.active_connections` is in-memory -> WS needs
  `ip_hash` affinity for >1 backend replica.
- A2A `TaskManager(max_concurrent=10)` + semaphore per instance -> per-instance
  concurrency cap 10 (matches 10-20 user target only with 2 orchestrators).
- GPU singletons: Ollama LLM (~9.1 GB) and LivePortrait share 11 GB VRAM.
- Singletons by design: postgres/redis/chromadb volumes, all nginx upstreams
  have a single `server` and no sticky policy.
- SSE streams (`tasks/sendSubscribe`) are self-contained per request ->
  specialists/orchestrator replicas can use plain round-robin, no affinity.

Scale-out recipe (when needed, before P8-S4 load test says so):
1. Specialists: `deploy.replicas: 2` + second `server` line in nginx upstream.
   No code changes (stateless per request).
2. Orchestrator: replicas 2 + round-robin; raises concurrent cap 10 -> 20.
3. Backend: replicas 2 + `ip_hash;` in `upstream backend` (WS affinity).
4. Do NOT replicate: llm-service, avatar-service, postgres, redis, chromadb,
   mediasoup (media state), coturn.

## Observability fire-test (P8-S1, 2026-09)

- Alert rules loaded and evaluating (`a2a_agent_alerts` + infra groups), 0 firing.
- Manual fire-test: POST /api/v2/alerts -> 200, alert ACTIVE, routed to
  `telegram` receiver, no delivery errors in alertmanager log. Arrival confirmed
  in Telegram chat 2026-09 (P8S1FireTest received).
- Grafana healthy (db ok), datasources provisioned (Prometheus/Loki/Jaeger).
- Timers active: daily-report 09:00 Kyiv, health check every 5 min, bot running.
- WARNING: `monitoring/alertmanager/alertmanager.yml` contains a hardcoded
  Telegram bot token + chat_id in git. Rotate via BotFather, then templatize
  (envsubst or config reload from .env-managed file). Do NOT expand scope
  without owner approval.

## Backup/DR validation (P8-S2, 2026-09)

- Cron 02:00 daily (`crontab -l`); NOTE: root runs a duplicate 03:00 job too
  (double backups) — needs sudo to remove, flagged not fixed.
- `restore.sh` rewritten: old version expected nonexistent layout
  (`ollama-data.tar.gz`, per-date dirs) and would stop the stack then restore
  NOTHING. New: `--check-only` (default, safe) validates all 4 artifacts;
  `--apply --yes` is the only destructive path.
- Real bugs found by check-only: (1) retention `find -mtime +30` deleted the
  fresh VRM copy (container mtimes 3+ months old) — backups silently shrank
  41M->32M; excluded rolling `vrm/` from age deletion. (2) `docker cp` nesting
  made `vrm/vrm/` — rm+recreate before copy. Verified: 210M total, 4/4 green
  (pg scratch-restore 12 tables, sqlite integrity ok).
- `backup.sh`: `chmod 600` on `config/env_*` snapshots (secrets).

## TLS assessment (P8-S3, 2026-09): self-signed stays, LE blocked

- Live cert: self-signed CN=31.128.183.2, valid 2026-06-19..2027-06-19. OK.
- `csai02.srv.karazin.ua` resolves publicly to 31.128.183.2 (DNS fine),
  certbot installed, ACME webroot path proven working through nginx.
- Blocker: inbound port 80 is filtered upstream (LE staging: timeout;
  direct-IP fetch from internet fails). http-01 impossible until opened.
- Prepared: `nginx/certbot` webroot volume mounted (compose) for future LE.
- To finish LE (needs sudo + network team): open inbound :80 (or DNS-01 with
  zone API), then:
  `certbot certonly --webroot -w /opt/ai-consultant/nginx/certbot
   -d csai02.srv.karazin.ua --email <owner>`,
  copy fullchain/privkey to `nginx/ssl/cert.pem|key.pem`, `nginx -s reload`.
- Fallback: regenerate self-signed before 2027-06 via `scripts/generate_ssl.sh`.

## Load test (P8-S4, 2026-09): 10 + 15 concurrent WS users

Tool: `scripts/load_test_ws.py` (`python3 load_test_ws.py N` from any host
with WS access). Query: short greeting, staggered starts.

| Users | OK | Wall | First token p50/p100 | Total p50/p100 |
|---|---|---|---|---|
| 10 | 10/10 | 12.9s | 10.4 / 11.5s | 10.4 / 11.6s |
| 15 | 15/15 | 17.5s | 13.4 / 15.0s | 13.4 / 15.4s |

- Zero failures, zero restarts, zero WS/orchestrator tracebacks. Degradation
  is linear queueing (single-GPU Ollama serializes; orchestrator cap 10
  queues, not rejects). GPU steady at 92 pct - no leak.
- vs single-user 4.7s: ~2-3x slower under load. Matches P7-S3 recipe trigger:
  add orchestrator replica when sustained p50 >15s.
- Duplicate backup: root also runs backup.sh daily at 03:00 (admin2 runs 02:00). Root-owned files pile up (admin2 retention cannot delete them). Remove with: `sudo crontab -l | grep -v backup.sh | sudo crontab -` (verify with `sudo crontab -l` first). Needs sudo - NOT yet executed.
