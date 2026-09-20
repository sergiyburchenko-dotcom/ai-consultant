import subprocess, base64

with open(r"C:\Code\Agent_consultant\scripts\backup.sh", "r", encoding="utf-8") as f:
    script_content = f.read()

encoded = base64.b64encode(script_content.encode()).decode()

host = "admin2@csai02.srv.karazin.ua"
key = r"C:\Users\Пользователь\.ssh\id_ed25519"

cmds = [
    f"echo '{encoded}' | base64 -d > /opt/ai-consultant/scripts/backup.sh",
    "chmod +x /opt/ai-consultant/scripts/backup.sh",
    "mkdir -p /opt/ai-consultant/backups",
]

for cmd in cmds:
    print(f"Running: {cmd[:60]}...")
    result = subprocess.run(
        ["ssh", "-p", "22382", "-i", key, "-o", "StrictHostKeyChecking=no", host, cmd],
        capture_output=True, text=True, timeout=30
    )
    if result.returncode != 0:
        print(f"  ERROR: {result.stderr.strip()}")
    else:
        print(f"  OK")

# Set up cron
cron_cmd = "echo '0 2 * * * /opt/ai-consultant/scripts/backup.sh >> /opt/ai-consultant/backups/backup.log 2>&1' | crontab -"
print(f"Setting up cron...")
result = subprocess.run(
    ["ssh", "-p", "22382", "-i", key, "-o", "StrictHostKeyChecking=no", host, cron_cmd],
    capture_output=True, text=True, timeout=30
)
if result.returncode != 0:
    print(f"  Cron ERROR: {result.stderr.strip()}")
else:
    print(f"  Cron OK")

# Verify
result = subprocess.run(
    ["ssh", "-p", "22382", "-i", key, "-o", "StrictHostKeyChecking=no", host, "crontab -l"],
    capture_output=True, text=True, timeout=30
)
print(f"Cron entries:\n{result.stdout.strip()}")
