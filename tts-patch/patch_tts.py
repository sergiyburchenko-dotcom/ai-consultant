"""Patch TTS synthesize endpoint to add auto-chunking for long text."""
import re

# Read the file from docker
import subprocess
original = subprocess.run(
    ["ssh", "-p", "22382", "-i", r"C:\Users\Пользователь\.ssh\id_ed25519",
     "admin2@csai02.srv.karazin.ua",
     "docker exec ai-consultant-tts cat /app/api/endpoints/synthesize.py"],
    capture_output=True, text=True
).stdout

# We need to replace the synthesize_json function to chunk long text
# The key: before calling tts_engine.synthesize, split text into sentences

# Find the section to patch - add a helper function and modify the synthesize_json endpoint
CHUNK_MARKER = '# ===========================\n# Synthesize (JSON)\n# ==========================='

# New chunked synthesize function
PATCH = '''import re
import asyncio
from typing import List

def _split_sentences(text: str) -> List[str]:
    """Split text into sentences for TTS chunking."""
    # Split on sentence boundaries
    sentences = re.split(r'(?<=[.!?;\\n])\\s+', text.strip())
    sentences = [s.strip() for s in sentences if s.strip()]
    if not sentences:
        return [text]
    # Merge very short sentences (< 10 chars) with previous
    merged = []
    for s in sentences:
        if merged and len(s) < 10:
            merged[-1] = merged[-1] + " " + s
        else:
            merged.append(s)
    return merged if merged else [text]

async def _synthesize_chunked(text: str, speaker, speed, sample_rate, put_accent, put_yo):
    """Synthesize long text by splitting into sentences and concatenating."""
    sentences = _split_sentences(text)
    
    if len(sentences) <= 1 or len(text) <= 300:
        # Short text, synthesize directly
        return await tts_engine.synthesize(
            text=text, speaker=speaker, speed=speed,
            sample_rate=sample_rate, put_accent=put_accent, put_yo=put_yo,
        )
    
    # Synthesize each sentence and concatenate
    all_audio = []
    total_duration = 0.0
    total_time = 0.0
    
    for sentence in sentences:
        try:
            result = await tts_engine.synthesize(
                text=sentence, speaker=speaker, speed=speed,
                sample_rate=sample_rate, put_accent=put_accent, put_yo=put_yo,
            )
            all_audio.append(result["audio"])
            total_duration += result["duration"]
            total_time += result["processing_time"]
        except Exception as e:
            logger.warning("chunk_synthesis_failed", sentence=sentence[:50], error=str(e))
            continue
    
    if not all_audio:
        raise SynthesisError("All chunks failed to synthesize")
    
    # Concatenate
    combined = np.concatenate(all_audio)
    sr = sample_rate or settings.DEFAULT_SAMPLE_RATE
    
    return {
        "audio": combined,
        "sample_rate": sr,
        "duration": total_duration,
        "text_length": len(text),
        "processing_time": total_time,
        "speaker": speaker,
    }

'''

# Insert the patch right before the CHUNK_MARKER
patched = original.replace(CHUNK_MARKER, PATCH + CHUNK_MARKER)

# Now replace the direct tts_engine.synthesize call in synthesize_json with _synthesize_chunked
old_call = '''        # Synthesize
        result = await tts_engine.synthesize(
            text=request.text,
            speaker=request.speaker,
            speed=request.speed,
            sample_rate=request.sample_rate,
            put_accent=request.put_accent,
            put_yo=request.put_yo,
        )'''

new_call = '''        # Synthesize (with auto-chunking for long text)
        result = await _synthesize_chunked(
            text=request.text,
            speaker=request.speaker,
            speed=request.speed,
            sample_rate=request.sample_rate,
            put_accent=request.put_accent,
            put_yo=request.put_yo,
        )'''

patched = patched.replace(old_call, new_call)

# Also fix the binary endpoint
old_binary_call = '''        result = await tts_engine.synthesize(
            text=text,
            speaker=speaker,
            speed=speed,
            sample_rate=sample_rate,
        )'''

new_binary_call = '''        result = await _synthesize_chunked(
            text=text,
            speaker=speaker,
            speed=speed,
            sample_rate=sample_rate,
            put_accent=True,
            put_yo=True,
        )'''

patched = patched.replace(old_binary_call, new_binary_call)

# Save patched file
with open(r"C:\Code\Agent_consultant\tts-patch\synthesize_patched.py", "w") as f:
    f.write(patched)

print(f"Original: {len(original)} chars")
print(f"Patched: {len(patched)} chars")
print(f"Diff: {len(patched) - len(original)} chars added")
