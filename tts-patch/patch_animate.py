"""Patch animate.py to add 'done' message after WS frame streaming."""
import subprocess

# Read the file from docker
result = subprocess.run(
    ["ssh", "-p", "22382", "-i", r"C:\Users\Пользователь\.ssh\id_ed25519",
     "admin2@csai02.srv.karazin.ua",
     "docker exec ai-consultant-avatar cat /app/api/endpoints/animate.py"],
    capture_output=True, text=True
)
original = result.stdout

# The _process_audio_ws function needs a "done" message at the end
old = """        for i, b64 in enumerate(frames_b64):
            await websocket.send_json({
                "type": "frame",
                "chunk_index": chunk["chunk_index"],
                "frame_index": chunk["chunk_start_frame"] + i,
                "timestamp": (chunk["chunk_start_frame"] + i) / fps,
                "jpeg_base64": b64,
            })


# ==================== HELPERS ===================="""

new = """        for i, b64 in enumerate(frames_b64):
            await websocket.send_json({
                "type": "frame",
                "chunk_index": chunk["chunk_index"],
                "frame_index": chunk["chunk_start_frame"] + i,
                "timestamp": (chunk["chunk_start_frame"] + i) / fps,
                "jpeg_base64": b64,
            })

    # Send done message to client
    await websocket.send_json({"type": "done"})


# ==================== HELPERS ===================="""

if old not in original:
    print("ERROR: Could not find target in animate.py")
    print("Available lines around target:")
    for i, line in enumerate(original.split('\n')):
        if 'for i, b64 in enumerate(frames_b64)' in line:
            for j in range(max(0, i-2), min(len(original.split('\n')), i+20)):
                print(f"  {j+1}: {original.split(chr(10))[j]}")
    exit(1)

patched = original.replace(old, new)

# Save locally
with open(r"C:\Code\Agent_consultant\tts-patch\animate_patched.py", "w") as f:
    f.write(patched)

print(f"Original: {len(original)} chars")
print(f"Patched: {len(patched)} chars")
print(f"Diff: {len(patched) - len(original)} chars added")
print("Patched file saved to tts-patch/animate_patched.py")
