#!/usr/bin/env bash
# Install Prometheus node_exporter and configure Prometheus to scrape it.
# Idempotent.
set -euo pipefail

if [ "$(id -u)" -ne 0 ]; then
  echo "Please run as root: sudo $0"
  exit 1
fi

echo "[monitoring] Setting up node_exporter..."

# Install (already done by base packages, but ensure)
if ! systemctl list-unit-files | grep -q prometheus-node-exporter; then
  apt-get install -y prometheus-node-exporter
fi

systemctl enable prometheus-node-exporter
systemctl restart prometheus-node-exporter

# Add to Prometheus
PROM_CONFIG="/opt/ai-consultant/monitoring/prometheus.yml"
if [ -f "$PROM_CONFIG" ] && ! grep -q "node-exporter" "$PROM_CONFIG"; then
  cat >> "$PROM_CONFIG" <<'EOF'

  - job_name: 'node-exporter'
    static_configs:
      - targets: ['node-exporter:9100']
        labels:
          instance: 'ai-consultant-server'
EOF
  echo "[monitoring] Added node-exporter scrape config to Prometheus"
fi

# Verify
curl -s http://localhost:9100/metrics | head -3

echo "[monitoring] ✓ node_exporter running on :9100"
