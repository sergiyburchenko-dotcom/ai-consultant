"""Test WebSocket connections to avatar and backend services."""
import asyncio
import json
import base64
import httpx

TOKEN = "6277942464a91f94b34a88bbd58bb8689cb70b6c26e4dfa6f482dd9825df82af"

async def test_avatar_ws_direct():
    """Test avatar WS endpoint directly (bypass nginx)."""
    import websockets
    print("\n=== Test 1: Avatar WS (direct:8001) ===")
    try:
        async with websockets.connect("ws://localhost:8001/api/v1/animate/ws") as ws:
            print("  Connected!")
            # Send config
            await ws.send(json.dumps({
                "type": "config",
                "avatar_id": "consultant_avatar",
                "fps": 25,
                "resolution": "256x256",
            }))
            resp = await asyncio.wait_for(ws.recv(), timeout=5)
            print(f"  Config ack: {resp[:100]}")
            
            # Send test PCM (1 second silence)
            import numpy as np
            silence = np.zeros(16000, dtype=np.int16).tobytes()
            await ws.send(silence)
            await ws.send(json.dumps({"type": "flush", "sample_rate": 16000}))
            
            # Wait for frames
            frame_count = 0
            try:
                while True:
                    msg = await asyncio.wait_for(ws.recv(), timeout=15)
                    data = json.loads(msg)
                    if data.get("type") == "frame":
                        frame_count += 1
                        if frame_count == 1:
                            print(f"  First frame: index={data.get('frame_index')} ts={data.get('timestamp')}")
                    elif data.get("type") == "done":
                        print(f"  Done! Total frames: {frame_count}")
                        break
            except asyncio.TimeoutError:
                print(f"  Timeout after {frame_count} frames")
            return True
    except Exception as e:
        print(f"  FAILED: {e}")
        return False


async def test_avatar_ws_via_nginx():
    """Test avatar WS through nginx (port 80)."""
    import websockets
    print("\n=== Test 2: Avatar WS (via nginx:80) ===")
    try:
        ws_url = f"ws://localhost:80/avatar/api/v1/animate/ws?token={TOKEN}"
        async with websockets.connect(ws_url) as ws:
            print("  Connected!")
            await ws.send(json.dumps({
                "type": "config",
                "avatar_id": "consultant_avatar",
                "fps": 25,
                "resolution": "256x256",
            }))
            resp = await asyncio.wait_for(ws.recv(), timeout=5)
            print(f"  Config ack: {resp[:100]}")
            
            # Send 1s silence
            import numpy as np
            silence = np.zeros(16000, dtype=np.int16).tobytes()
            await ws.send(silence)
            await ws.send(json.dumps({"type": "flush", "sample_rate": 16000}))
            
            frame_count = 0
            try:
                while True:
                    msg = await asyncio.wait_for(ws.recv(), timeout=15)
                    data = json.loads(msg)
                    if data.get("type") == "frame":
                        frame_count += 1
                    elif data.get("type") == "done":
                        break
            except asyncio.TimeoutError:
                pass
            print(f"  Frames: {frame_count}")
            return True
    except Exception as e:
        print(f"  FAILED: {e}")
        return False


async def test_backend_ws():
    """Test backend chat WS endpoint."""
    import websockets
    print("\n=== Test 3: Backend Chat WS ===")
    try:
        ws_url = f"ws://localhost:80/api/v1/chat/chat/ws"
        async with websockets.connect(ws_url) as ws:
            print("  Connected!")
            # Should get session message
            msg = await asyncio.wait_for(ws.recv(), timeout=10)
            data = json.loads(msg)
            print(f"  Session: {data.get('type')} id={data.get('session_id', '')[:8]}...")
            
            # Send a message
            await ws.send(json.dumps({
                "type": "message",
                "content": "Привіт!",
                "stream": False,
            }))
            
            # Collect responses
            responses = []
            try:
                while True:
                    msg = await asyncio.wait_for(ws.recv(), timeout=30)
                    data = json.loads(msg)
                    responses.append(data.get("type", "?"))
                    if data.get("type") == "end":
                        break
            except asyncio.TimeoutError:
                pass
            print(f"  Response types: {responses}")
            return True
    except Exception as e:
        print(f"  FAILED: {e}")
        return False


async def test_tts_chunking():
    """Test TTS with long text (auto-chunking)."""
    print("\n=== Test 4: TTS auto-chunking (long text) ===")
    long_text = """Наш університет має багато факультетів. Серед них факультет економіки, 
    юридичний факультет, філологічний факультет, математичний факультет, 
    фізичний факультет, хімічний факультет, біологічний факультет, 
    медичний факультет, факультет іноземних мов, історичний факультет,
    географічний факультет, соціологічний факультет, психологічний факультет,
    філософський факультет, факультет комп'ютерних наук, енергетичний факультет,
    радіофізичний факультет, аграрний факультет, факультет міжнародних відносин,
    навчально-науковий інститут «Інститут державного управління»."""
    
    async with httpx.AsyncClient(timeout=60.0) as client:
        r = await client.post(
            "http://localhost:8003/v1/tts",
            json={"text": long_text, "speaker": "uk_ua_female_1"},
        )
        print(f"  Status: {r.status_code}")
        if r.status_code == 200:
            data = r.json()
            print(f"  Duration: {data.get('duration', 0):.1f}s")
            print(f"  Processing: {data.get('processing_time', 0):.1f}s")
            return True
        else:
            print(f"  Error: {r.text[:200]}")
            return False


async def main():
    results = {}
    results["avatar_ws_direct"] = await test_avatar_ws_direct()
    results["avatar_ws_nginx"] = await test_avatar_ws_via_nginx()
    results["backend_ws"] = await test_backend_ws()
    results["tts_chunking"] = await test_tts_chunking()
    
    print("\n=== SUMMARY ===")
    for k, v in results.items():
        print(f"  {k}: {'OK' if v else 'FAILED'}")


if __name__ == "__main__":
    asyncio.run(main())
