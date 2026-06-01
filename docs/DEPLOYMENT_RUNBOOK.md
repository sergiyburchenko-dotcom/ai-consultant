# Server Deployment Runbook

Step-by-step guide for deploying AI Consultant to a fresh Ubuntu server.

## Pre-requisites

### Server requirements
- **OS**: Ubuntu 22.04 LTS or 24.04 LTS
- **CPU**: 8+ cores (Intel i9 / AMD Ryzen recommended)
- **RAM**: 32 GB minimum (128 GB recommended)
- **Disk**: 100 GB+ free (for Docker images + LLM models + data)
- **GPU**: NVIDIA with 12+ GB VRAM, NVIDIA driver installed
- **Network**: Public IP, ports 22, 80, 443 open

### Domain requirements
- A registered domain (e.g. `consultant.example.com`)
- DNS A record pointing to the server's public IP
- DNS propagation completed (check: `dig +short consultant.example.com`)

### Local requirements
- SSH client
- SSH key (`ssh-keygen -t ed25519`)
- Web browser for verification

---

## Phase A: Server preparation (10 minutes)

### A1. Get server access

Choose one of:
- **Cloud**: Hetzner, DigitalOcean, AWS, GCP, Azure
- **On-premise**: physical machine
- **VPS**: any provider with Ubuntu 22.04/24.04 image

### A2. Initial server setup

```bash
# Connect as root (or use cloud provider's web console)
ssh root@YOUR_SERVER_IP

# Update system
apt update && apt upgrade -y

# Create non-root user (skip if your provider already created one)
adduser deploy
usermod -aG sudo deploy

# Add your SSH public key
mkdir -p /home/deploy/.ssh
echo "ssh-ed25519 AAAA...your-key... deploy@your-laptop" > /home/deploy/.ssh/authorized_keys
chown -R deploy:deploy /home/deploy/.ssh
chmod 700 /home/deploy/.ssh
chmod 600 /home/deploy/.ssh/authorized_keys

# Verify SSH key works BEFORE hardening
# (open a NEW terminal and test: ssh deploy@YOUR_SERVER_IP)
```

### A3. Configure DNS

In your domain registrar's DNS settings:
```
Type: A
Host: consultant.example.com (or @)
Value: YOUR_SERVER_IP
TTL: 300 (5 minutes)
```

Wait for propagation: `dig +short consultant.example.com` should return your server IP.

### A4. Configure firewall at provider level

Most cloud providers have an external firewall. Ensure:
- Port 22 (SSH) — open
- Port 80 (HTTP) — open
- Port 443 (HTTPS) — open
- Port 10000-20000 UDP (WebRTC) — open

(Internal ufw will be configured by the script.)

---

## Phase B: Pre-flight check (2 minutes)

On the server, as `deploy` user:

```bash
# Clone the repo
git clone https://github.com/sergiyburchenko-dotcom/ai-consultant.git /opt/ai-consultant
cd /opt/ai-consultant

# Run pre-flight check
sudo bash scripts/server/preflight.sh
```

Expected output: `✓ Ready to provision.`

If any `✗ Critical issues found`, fix them before continuing:
- Missing SSH keys → add them (you'll be locked out otherwise)
- Occupied ports → stop those services
- DNS not resolving → wait or check record

---

## Phase C: Provisioning (15-30 minutes)

```bash
cd /opt/ai-consultant

# Full provisioning (skip SSL for now, do it separately)
sudo DOMAIN=consultant.example.com ADMIN_EMAIL=admin@consultant.example.com \
  bash scripts/server/provision.sh --skip-ssl
```

What this does (in order):
1. Installs base packages (Docker, certbot, fail2ban, node_exporter, ...)
2. Creates 8GB swap file
3. Hardens SSH (key-only, no root, modern ciphers)
4. Configures UFW firewall
5. Installs/configures fail2ban
6. Enables unattended security updates
7. Installs Docker + NVIDIA Container Toolkit
8. Clones the repo to `/opt/ai-consultant`
9. Installs node_exporter for Prometheus
10. Installs backup cron
11. Deploys the app (env, build, up, healthcheck, model pull)

**Duration**: 15-30 minutes depending on network (mostly Docker image pulls).

### C1. Important: don't close your SSH session

After SSH hardening runs, your current session may continue working, but new connections require:
- Your SSH key
- Port 22 (or custom port)

Test from a NEW terminal:
```bash
ssh deploy@YOUR_SERVER_IP
# OR if you changed the port:
ssh -p 22 deploy@YOUR_SERVER_IP
```

If locked out, use the cloud provider's web console (VNC/serial) to fix `/etc/ssh/sshd_config`.

---

## Phase D: SSL setup (5 minutes)

After provisioning completes successfully:

```bash
cd /opt/ai-consultant
sudo make setup-ssl DOMAIN=consultant.example.com EMAIL=admin@consultant.example.com
```

This will:
- Install Let's Encrypt certificate via `certbot --nginx`
- Configure HTTPS redirect
- Set up auto-renewal timer

Verify:
```bash
curl -I https://consultant.example.com
# Should return 200 OK
```

---

## Phase E: Verification (10 minutes)

```bash
cd /opt/ai-consultant

# Check all services are running
docker compose ps

# Check health endpoints
curl http://localhost:8000/health    # backend
curl http://localhost:8001/health    # avatar
curl http://localhost:8002/health    # stt
curl http://localhost:8003/health    # tts
curl http://localhost:8004/health    # llm

# Check GPU is accessible
docker compose exec ollama nvidia-smi

# Check A2A orchestrator
curl http://localhost:8000/.well-known/agent.json | jq .

# Check knowledge base
docker compose exec chromadb curl http://localhost:8000/api/v1/heartbeat

# Run integration tests
make test-integration
```

### Web UI checks

Open in browser:
- `https://consultant.example.com` — Frontend (should load)
- `https://consultant.example.com/api/v1/docs` — Backend API docs
- `https://consultant.example.com:3001` — Grafana (login: admin / GRAFANA_PASSWORD)

### Functional smoke test

1. Open `https://consultant.example.com`
2. Type "Привіт" in the chat
3. Should get a Ukrainian response
4. Click microphone icon → speak
5. Should transcribe and respond with voice
6. Avatar should animate

---

## Phase F: Post-deployment (1 hour)

### F1. Configure Grafana

1. Login to `https://consultant.example.com:3001`
2. Go to Configuration → Data Sources → Prometheus (should be pre-configured)
3. Import dashboards:
   - Node Exporter Full (ID: 1860)
   - Docker Container (ID: 893)
   - NVIDIA GPU (ID: 12239)
4. Set up alerts:
   - High CPU (>80% for 5min)
   - High RAM (>90% for 5min)
   - GPU temperature (>80°C)
   - Disk space (<10% free)
   - Container down

### F2. Test backup

```bash
sudo bash scripts/backup.sh
# Check /opt/ai-consultant/data/backups/
ls -lh /opt/ai-consultant/data/backups/
```

### F3. Test restore (on a different machine or test environment)

```bash
sudo bash scripts/restore.sh /opt/ai-consultant/data/backups/ai-consultant-YYYY-MM-DD.tar.gz
```

### F4. Security audit

```bash
# Check open ports
sudo ufw status verbose

# Check fail2ban
sudo fail2ban-client status sshd

# Check SSH config
sudo sshd -T | grep -E "passwordauth|permitroot|port"

# Check running services
docker compose ps

# Check for security updates
sudo unattended-upgrade --dry-run
```

### F5. Performance baseline

```bash
# CPU benchmark
sysbench cpu --cpu-max-prime=20000 run

# Disk I/O
sysbench fileio --file-total-size=1G prepare
sysbench fileio --file-total-size=1G --file-test-mode=rndrw run
sysbench fileio --file-total-size=1G cleanup

# GPU
nvidia-smi
```

### F6. Knowledge base seeding

```bash
# Add your KB documents to data/kb/
mkdir -p data/kb/{faq,admission,faculty,career,documents}
# ... add .md files ...
make ingest-kb
```

---

## Phase G: Ongoing operations

### Daily
- Check Grafana dashboards
- Review error logs: `docker compose logs --tail=100 backend`

### Weekly
- Review backup logs: `tail /var/log/ai-consultant-backup.log`
- Check disk space: `df -h`
- Update dependencies: `make update-agents && docker compose pull`

### Monthly
- Rotate logs (automatic via logrotate)
- Review and update knowledge base
- Security audit: `sudo unattended-upgrade --dry-run`
- Test backup restore procedure
- Review and rotate secrets in `.env`

### Quarterly
- Update LLM model to latest version
- Performance review (latency, throughput)
- Capacity planning
- Disaster recovery drill

---

## Troubleshooting

### Service won't start
```bash
docker compose logs SERVICE_NAME
docker compose restart SERVICE_NAME
```

### Out of disk
```bash
# Clean Docker
docker system prune -a --volumes
# Clean old backups
find /opt/ai-consultant/data/backups/ -mtime +30 -delete
# Clean LLM model cache
docker compose exec ollama ollama rm unused-model
```

### Out of memory
```bash
free -h
# Check which containers are using RAM
docker stats --no-stream
# Increase swap
sudo bash scripts/server/setup-swap.sh 16
```

### GPU not detected
```bash
nvidia-smi
sudo systemctl restart docker
docker compose restart ollama avatar-service
```

### SSL renewal fails
```bash
sudo certbot certificates
sudo certbot renew --dry-run
sudo systemctl status certbot.timer
```

### Rollback deployment
```bash
cd /opt/ai-consultant
git log --oneline -10  # find previous good commit
git checkout <commit-hash>
docker compose up -d --build
```

### Complete rebuild
```bash
cd /opt/ai-consultant
docker compose down -v
docker system prune -a --volumes
make server-deploy REBUILD=1
```

---

## Emergency contacts

- **Server provider**: Hetzner / DO / AWS support
- **Domain registrar**: check WHOIS
- **Internal**: devops@your-org.com

---

## Appendix: Port allocation

| Port | Service | Protocol |
|------|---------|----------|
| 22 | SSH | TCP |
| 80 | HTTP (nginx) | TCP |
| 443 | HTTPS (nginx) | TCP |
| 3000 | Frontend (Next.js) | TCP |
| 3001 | Grafana | TCP |
| 5432 | PostgreSQL | TCP |
| 6379 | Redis | TCP |
| 8000 | Backend API | TCP |
| 8001 | Avatar Service | TCP |
| 8002 | STT Service | TCP |
| 8003 | TTS Service | TCP |
| 8004 | LLM Service | TCP |
| 8005 | Orchestrator | TCP |
| 8006 | Embedding Service | TCP |
| 8101-8105 | Specialist Agents (FAQ, Admission, Faculty, Career, Documents) | TCP |
| 9090 | Prometheus | TCP |
| 9100 | node_exporter | TCP |
| 10000-20000 | WebRTC media | UDP |

Only ports 22, 80, 443, 3000, 3001, 9100, and 10000-20000 UDP should be exposed externally. All internal ports (5432, 8000-8105) should be on the internal Docker network only.
