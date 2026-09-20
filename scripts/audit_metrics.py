import json
import urllib.request
import urllib.parse
import base64

pbase = "http://localhost:9090/api/v1"

def prom_query(q):
    encoded = urllib.parse.quote(q)
    return json.loads(urllib.request.urlopen(f"{pbase}/query?query={encoded}").read())

# Container names
print("=== CONTAINER NAMES ===")
r = prom_query('count by (name) (container_cpu_usage_seconds_total)')
for item in r.get("data", {}).get("result", []):
    name = item["metric"].get("name", "?")
    print(f"  {name}")

# Disk
print("\n=== DISK SPACE ===")
r = prom_query('(1 - node_filesystem_avail_bytes{fstype!~"tmpfs|overlay"} / node_filesystem_size_bytes{fstype!~"tmpfs|overlay"}) * 100')
for item in r.get("data", {}).get("result", []):
    mp = item["metric"].get("mountpoint", "?")
    val = float(item["value"][1])
    print(f"  {mp}: {val:.1f}%")

# Node memory
print("\n=== NODE MEMORY ===")
r = prom_query('node_memory_MemTotal_bytes')
for item in r.get("data", {}).get("result", []):
    total = float(item["value"][1]) / (1024**3)
    print(f"  Total: {total:.1f} GB")
r = prom_query('node_memory_MemAvailable_bytes')
for item in r.get("data", {}).get("result", []):
    avail = float(item["value"][1]) / (1024**3)
    print(f"  Available: {avail:.1f} GB")

# Container restarts
print("\n=== CONTAINER RESTARTS ===")
r = prom_query('increase(container_tasks_state{name=~"ai-consultant-.*"}[1h])')
for item in r.get("data", {}).get("result", []):
    name = item["metric"].get("name", "?")
    state = item["metric"].get("state", "?")
    val = item["value"][1]
    print(f"  {name} ({state}): {val}")

# Uptime
print("\n=== HOST UPTIME ===")
r = prom_query('node_time_seconds - node_boot_time_seconds')
for item in r.get("data", {}).get("result", []):
    secs = float(item["value"][1])
    days = secs / 86400
    print(f"  Uptime: {days:.1f} days")

# Network
print("\n=== NETWORK INTERFACES ===")
r = prom_query('node_network_receive_bytes_total{device!~"lo|veth.*|docker.*|br-.*"}')
seen = set()
for item in r.get("data", {}).get("result", []):
    dev = item["metric"].get("device", "?")
    if dev not in seen:
        seen.add(dev)
        print(f"  {dev}")

# GPU power
print("\n=== GPU DETAILS ===")
r = prom_query('DCGM_FI_DEV_POWER_USAGE')
for item in r.get("data", {}).get("result", []):
    print(f"  Power: {item['value'][1]} W")
r = prom_query('DCGM_FI_DEV_SM_CLOCK')
for item in r.get("data", {}).get("result", []):
    print(f"  SM Clock: {item['value'][1]} MHz")
r = prom_query('DCGM_FI_DEV_MEM_CLOCK')
for item in r.get("data", {}).get("result", []):
    print(f"  Mem Clock: {item['value'][1]} MHz")

# Redis
print("\n=== REDIS ===")
for m in ["redis_connected_clients", "redis_used_memory", "redis_commands_processed_total"]:
    r = prom_query(m)
    for item in r.get("data", {}).get("result", []):
        val = item["value"][1]
        if "memory" in m:
            val = f"{float(val)/(1024*1024):.1f} MB"
        print(f"  {m}: {val}")
