"""Full E2E pipeline test: Orchestrator -> TTS -> Avatar animation"""
import httpx, asyncio, base64, json, time, os

INTERNAL_TOKEN = "6277942464a91f94b34a88bbd58bb8689cb70b6c26e4dfa6f482dd9825df82af"
FRAMES_DIR = "C:/Code/Agent_consultant/frames"
MAX_TTS_CHARS = 800

async def test():
    print("=" * 60)
    print("FULL PIPELINE TEST: Orchestrator -> TTS -> Avatar")
    print("=" * 60)

    t0 = time.time()
    async with httpx.AsyncClient(timeout=180.0) as client:

        # Step 1: Orchestrator
        print("\n[1/3] Orchestrator (FAQ)...")
        t = time.time()
        r = await client.post(
            "http://localhost:8000/orchestrate",
            json={"message": "Які факультети є в університеті?", "session_id": "pipeline-test"},
        )
        print(f"  Status: {r.status_code}  ({time.time()-t:.1f}s)")
        if r.status_code != 200:
            print(f"  ERROR: {r.text[:300]}")
            return
        data = r.json()
        reply = data.get("response", data.get("reply", ""))
        agent = data.get("agent", data.get("metadata", {}).get("agent", "?"))
        print(f"  Agent: {agent}")
        print(f"  Reply ({len(reply)} chars): {reply[:200]}...")

        # Step 2: TTS (truncate if too long)
        tts_text = reply[:MAX_TTS_CHARS] if len(reply) > MAX_TTS_CHARS else reply
        print(f"\n[2/3] TTS ({len(tts_text)} chars)...")
        t = time.time()
        r = await client.post(
            "http://localhost:8003/v1/tts",
            json={"text": tts_text, "speaker": "uk_ua_female_1"},
        )
        print(f"  Status: {r.status_code}  ({time.time()-t:.1f}s)")
        if r.status_code != 200:
            print(f"  ERROR: {r.text[:300]}")
            return
        tts = r.json()
        audio_b64 = tts["audio_base64"]
        audio_bytes = base64.b64decode(audio_b64)
        duration = tts.get("duration", 0)
        print(f"  Duration: {duration:.1f}s  Audio: {len(audio_bytes)} bytes")

        # Step 3: Avatar animation
        print("\n[3/3] Avatar animation...")
        t = time.time()
        r = await client.post(
            "http://localhost:8001/api/v1/animate/from-audio",
            files={"audio": ("reply.wav", audio_bytes, "audio/wav")},
            data={
                "avatar_id": "consultant_avatar",
                "fps": "25",
                "resolution": "512x512",
                "enhance_lipsync": "true",
            },
            headers={"X-Internal-Token": INTERNAL_TOKEN},
        )
        elapsed = time.time() - t
        print(f"  Status: {r.status_code}  ({elapsed:.1f}s)")
        if r.status_code != 200:
            print(f"  ERROR: {r.text[:300]}")
            return
        avatar = r.json()
        fc = avatar.get("frame_count", 0)
        print(f"  Frames: {fc}  Duration: {avatar.get('duration',0):.1f}s  RTF: {avatar.get('rtf',0):.2f}")

        frames_b64 = avatar.get("frames_base64", [])
        preview_b64 = avatar.get("preview_frames_base64", [])
        print(f"  frames_base64: {len(frames_b64)}  preview: {len(preview_b64)}")

        if frames_b64:
            os.makedirs(FRAMES_DIR, exist_ok=True)
            for i, b64 in enumerate(frames_b64[:5]):
                img_path = os.path.join(FRAMES_DIR, f"frame_{i}.jpg")
                with open(img_path, "wb") as f:
                    f.write(base64.b64decode(b64))
                print(f"  Saved: {img_path}")
        elif preview_b64:
            os.makedirs(FRAMES_DIR, exist_ok=True)
            for i, b64 in enumerate(preview_b64):
                img_path = os.path.join(FRAMES_DIR, f"preview_{i}.jpg")
                with open(img_path, "wb") as f:
                    f.write(base64.b64decode(b64))
                print(f"  Saved: {img_path}")

    total = time.time() - t0
    print(f"\n{'=' * 60}")
    print(f"PIPELINE COMPLETE  Total: {total:.1f}s")
    print(f"  Steps: Orchestrator({data.get('agent','?')}) -> TTS({duration:.1f}s) -> Avatar({fc} frames, RTF {avatar.get('rtf',0):.2f})")
    print(f"{'=' * 60}")

asyncio.run(test())
