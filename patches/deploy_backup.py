import subprocess

commands = [
    "sudo cp /tmp/backup.sh /opt/ai-consultant/scripts/backup.sh",
    "sudo chmod +x /opt/ai-consultant/scripts/backup.sh",
    "sudo mkdir -p /opt/ai-consultant/backups",
    "echo '0 2 * * * /opt/ai-consultant/scripts/backup.sh >> /var/log/ai-consultant-backup.log 2>&1' | sudo crontab -",
]

for cmd in commands:
    print(f"Running: {cmd}")
    result = subprocess.run(
        ["ssh", "-p", "22382", "-i", r"C:\Users\Пользователь\.ssh\id_ed25519",
         "-o", "StrictHostKeyChecking=no",
         "admin2@csai02.srv.karazin.ua", cmd],
        capture_output=True, text=True, timeout=30
    )
    if result.stdout:
        print(f"  Output: {result.stdout.strip()}")
    if result.stderr:
        print(f"  Error: {result.stderr.strip()}")
