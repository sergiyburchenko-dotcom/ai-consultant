import json
req = {"message": "Як отримати роботу після закінчення університету?", "language": "uk"}
with open("/tmp/chat.json", "w") as f:
    json.dump(req, f)
