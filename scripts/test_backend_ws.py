"""Test backend WS via the same path the frontend uses."""
import asyncio, json

async def test():
    import websockets
    print("Backend WS at /api/v1/chat/chat/ws...")
    try:
        ws = await websockets.connect("ws://localhost:80/api/v1/chat/chat/ws")
        msg = await asyncio.wait_for(ws.recv(), 10)
        data = json.loads(msg)
        print(f"  Got: type={data.get('type')} session_id={data.get('session_id', '')[:8]}...")
        await ws.close()
        print("  PASS")
    except Exception as e:
        print(f"  FAIL: {e}")

asyncio.run(test())
