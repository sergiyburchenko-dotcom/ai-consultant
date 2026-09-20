import httpx, asyncio

TOKEN = "6277942464a91f94b34a88bbd58bb8689cb70b6c26e4dfa6f482dd9825df82af"

async def test():
    async with httpx.AsyncClient(timeout=120.0) as client:
        # Upload audio file for animation
        with open('/tmp/test_tts.wav', 'rb') as f:
            files = {'audio': ('test.wav', f, 'audio/wav')}
            data = {
                'avatar_id': 'consultant_avatar',
                'fps': '25',
                'resolution': '512x512',
                'enhance_lipsync': 'true'
            }
            headers = {'X-Internal-Token': TOKEN}
            
            print("Sending animation request...")
            r = await client.post(
                'http://localhost:8001/api/v1/animate/from-audio',
                files=files,
                data=data,
                headers=headers
            )
            print(f"Status: {r.status_code}")
            if r.status_code == 200:
                result = r.json()
                print(f"Frames: {len(result.get('frames', []))}")
                print(f"Duration: {result.get('duration_ms', 0)}ms")
                print(f"Resolution: {result.get('resolution', 'N/A')}")
            else:
                print(f"Error: {r.text[:500]}")

asyncio.run(test())
