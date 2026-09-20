"""Quick test: avatar WS sends done message."""
import asyncio, json, numpy as np

async def test():
    import websockets
    print("Avatar WS test (with done message fix)...")
    async with websockets.connect("ws://localhost:8001/api/v1/animate/ws") as ws:
        await ws.send(json.dumps({
            "type": "config",
            "avatar_id": "consultant_avatar",
            "fps": 25,
            "resolution": "256x256",
        }))
        resp = await asyncio.wait_for(ws.recv(), timeout=5)
        print(f"  Config: {resp[:80]}")

        # Send 1 second of PCM silence
        silence = np.zeros(16000, dtype=np.int16).tobytes()
        await ws.send(silence)
        await ws.send(json.dumps({"type": "flush", "sample_rate": 16000}))

        frame_count = 0
        got_done = False
        try:
            while True:
                msg = await asyncio.wait_for(ws.recv(), timeout=30)
                data = json.loads(msg)
                if data.get("type") == "frame":
                    frame_count += 1
                elif data.get("type") == "done":
                    got_done = True
                    print(f"  DONE received after {frame_count} frames!")
                    break
        except asyncio.TimeoutError:
            print(f"  TIMEOUT (got {frame_count} frames, no done)")
        
        print(f"  Result: {'PASS' if got_done else 'FAIL'}")

asyncio.run(test())
