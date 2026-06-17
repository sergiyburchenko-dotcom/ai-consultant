"""Quick TTS test."""
import httpx, asyncio, json

async def test():
    async with httpx.AsyncClient(timeout=30.0) as client:
        # Test TTS endpoint as frontend would call it
        r = await client.post(
            "http://localhost:8003/v1/tts",
            json={"text": "Test", "speaker": "uk_ua_001", "speed": 1.0, "format": "wav"},
        )
        print(f"Status: {r.status_code}")
        if r.status_code == 200:
            data = r.json()
            print(f"Audio base64: {len(data.get('audio_base64', ''))} chars")
            print(f"Duration: {data.get('duration', 0):.1f}s")
            print(f"Sample rate: {data.get('sample_rate')}")
        else:
            print(f"Error: {r.text[:300]}")

        # Also test via nginx
        r2 = await client.post(
            "http://localhost:80/tts/v1/tts",
            json={"text": "Test", "speaker": "uk_ua_001", "speed": 1.0, "format": "wav"},
        )
        print(f"\nVia nginx: {r2.status_code}")
        if r2.status_code == 200:
            data = r2.json()
            print(f"Audio base64: {len(data.get('audio_base64', ''))} chars")

asyncio.run(test())
