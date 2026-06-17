import httpx, asyncio, base64, json

TOKEN = "6277942464a91f94b34a88bbd58bb8689cb70b6c26e4dfa6f482dd9825df82af"

async def test():
    async with httpx.AsyncClient(timeout=120.0) as client:
        # Step 1: Get TTS audio
        print("1. Generating TTS audio...")
        tts_resp = await client.post(
            'http://localhost:8003/v1/tts',
            json={"text": "Університет має 13 гуртожитків для студентів.", "speaker": "uk_ua_female_1"}
        )
        tts_data = tts_resp.json()
        audio_bytes = base64.b64decode(tts_data['audio_base64'])
        
        # Save as WAV file
        with open('/tmp/test_audio.wav', 'wb') as f:
            f.write(audio_bytes)
        print(f"   TTS: {len(audio_bytes)} bytes, {tts_data['duration']:.1f}s")
        
        # Step 2: Animate avatar
        print("2. Animating avatar...")
        with open('/tmp/test_audio.wav', 'rb') as f:
            files = {'audio': ('test.wav', f, 'audio/wav')}
            data = {
                'avatar_id': 'consultant_avatar',
                'fps': '25',
                'resolution': '512x512',
                'enhance_lipsync': 'true'
            }
            headers = {'X-Internal-Token': TOKEN}
            
            r = await client.post(
                'http://localhost:8001/api/v1/animate/from-audio',
                files=files,
                data=data,
                headers=headers
            )
            print(f"   Status: {r.status_code}")
            if r.status_code == 200:
                result = r.json()
                frames = result.get('frames', [])
                print(f"   Frames: {len(frames)}")
                print(f"   Duration: {result.get('duration_ms', 0)}ms")
                print(f"   FPS: {result.get('fps', 'N/A')}")
                print(f"   Resolution: {result.get('resolution', 'N/A')}")
                if frames:
                    print(f"   First frame size: {len(frames[0])} chars (base64)")
            else:
                print(f"   Error: {r.text[:300]}")
        
        print("\n=== PIPELINE TEST COMPLETE ===")

asyncio.run(test())
