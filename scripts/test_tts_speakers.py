"""Quick TTS test with various speakers."""
import httpx, asyncio

async def test():
    async with httpx.AsyncClient(timeout=30.0) as client:
        for speaker in ["mykyta", "random", "uk_ua_001", None]:
            params = {"text": "Привіт! Я консультант університету."}
            if speaker:
                params["speaker"] = speaker
            r = await client.post("http://localhost:8003/v1/tts", json=params)
            label = speaker or "None"
            if r.status_code == 200:
                data = r.json()
                print(f"  {label}: OK ({data.get('duration', 0):.1f}s)")
            else:
                err = r.json().get("message", r.text[:100])
                print(f"  {label}: FAIL ({r.status_code}) {err}")

asyncio.run(test())
