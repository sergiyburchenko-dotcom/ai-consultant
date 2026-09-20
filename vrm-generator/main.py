"""VRM Generator Service — Photo → 3D VRM avatar.

Pipeline:
  Photo → TripoSR (GLB) → Blender headless (VRM) → stored in avatar-service
"""
import asyncio
import os
import subprocess
import tempfile
import time
import uuid
from pathlib import Path
from typing import Optional

import httpx
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="VRM Generator", version="1.0.0")

cors_origins = os.environ.get("CORS_ORIGINS", "http://localhost:3000,http://localhost").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["*"],
)

# Config
TRIPOSR_DIR = os.environ.get("TRIPOSR_DIR", "/workspace/TripoSR")
BLENDER_PATH = os.environ.get("BLENDER_PATH", "/opt/blender/blender")
OUTPUT_DIR = Path(os.environ.get("OUTPUT_DIR", "/workspace/output"))
CACHE_DIR = Path(os.environ.get("CACHE_DIR", "/workspace/cache"))
AVATAR_SERVICE_URL = os.environ.get("AVATAR_SERVICE_URL", "http://avatar-service:8001")
OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://llm-service:11434")
INTERNAL_TOKEN = os.environ.get("INTERNAL_SERVICE_TOKEN", "")

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
CACHE_DIR.mkdir(parents=True, exist_ok=True)

# Job storage
jobs: dict[str, dict] = {}


async def _unload_ollama():
    """Unload Ollama model to free GPU memory for TripoSR."""
    try:
        async with httpx.AsyncClient(timeout=5) as client:
            resp = await client.get(f"{OLLAMA_URL}/api/ps")
            if resp.status_code == 200:
                data = resp.json()
                models = data.get("models", [])
                if models:
                    for m in models:
                        name = m.get("name", "")
                        if name:
                            await client.post(f"{OLLAMA_URL}/api/generate", json={"model": name, "keep_alive": 0})
                            print(f"[VRM] Unloaded Ollama model: {name}")
                    await asyncio.sleep(3)
                else:
                    print("[VRM] No Ollama models loaded, skipping unload")
            else:
                print(f"[VRM] Ollama not responding (status {resp.status_code}), skipping unload")
    except Exception as e:
        print(f"[VRM] Ollama already stopped or unreachable, skipping: {e}")


async def _reload_ollama():
    """Reload Ollama model after generation."""
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            await client.post(f"{OLLAMA_URL}/api/generate", json={"model": "consultant-uk", "keep_alive": -1})
            print("[VRM] Reloaded Ollama model")
    except Exception as e:
        print(f"[VRM] Ollama not available for reload, skipping: {e}")


@app.get("/health")
async def health():
    return {"status": "ok", "service": "vrm-generator"}


@app.post("/generate")
async def generate_vrm(
    photo: UploadFile = File(...),
    name: str = Form(...),
    description: str = Form(""),
    mc_resolution: int = Form(256),
    bake_texture: bool = Form(False),
    texture_resolution: int = Form(512),
    enable_rig: bool = Form(True),
):
    """Generate VRM avatar from a photo.

    1. Receives photo
    2. Runs TripoSR → GLB
    3. Runs Blender headless → VRM
    4. Uploads VRM to avatar-service
    """
    # Validate input
    if not photo.content_type or not photo.content_type.startswith("image/"):
        raise HTTPException(400, "File must be an image")

    photo_data = await photo.read()
    if len(photo_data) > 20 * 1024 * 1024:
        raise HTTPException(413, "Image too large (max 20MB)")

    job_id = str(uuid.uuid4())[:8]
    jobs[job_id] = {"status": "processing", "progress": 0, "started_at": time.time()}

    # Save photo to temp file
    job_dir = OUTPUT_DIR / job_id
    job_dir.mkdir(parents=True, exist_ok=True)

    ext = "png"
    if photo.content_type == "image/jpeg":
        ext = "jpg"
    elif photo.content_type == "image/webp":
        ext = "webp"

    photo_path = job_dir / f"input.{ext}"
    photo_path.write_bytes(photo_data)

    try:
        # Step 0: Unload Ollama to free GPU memory
        jobs[job_id]["progress"] = 5
        jobs[job_id]["step"] = "freeing_gpu"
        await _unload_ollama()

        # Step 1: TripoSR → GLB
        jobs[job_id]["progress"] = 10
        jobs[job_id]["step"] = "triosr"

        glb_path = await _run_triposr(
            photo_path=photo_path,
            output_dir=job_dir,
            mc_resolution=mc_resolution,
            bake_texture=bake_texture,
            texture_resolution=texture_resolution,
        )

        if not glb_path or not glb_path.exists():
            raise Exception("TripoSR failed to generate GLB")

        # Fix GLB: trimesh 4.0.5 truncates JSON to 1000 bytes
        # Re-export via trimesh to produce valid GLB
        jobs[job_id]["progress"] = 55
        jobs[job_id]["step"] = "fixing_glb"
        glb_path = await _fix_glb(glb_path)

        jobs[job_id]["progress"] = 60
        jobs[job_id]["step"] = "blender"

        # Step 2: Blender GLB → VRM (with rigging)
        vrm_path = job_dir / f"{name.lower().replace(' ', '_')}.vrm"
        await _run_blender_glb_to_vrm(glb_path, vrm_path, enable_rig=enable_rig)

        if not vrm_path.exists():
            raise Exception("Blender failed to convert GLB to VRM")

        jobs[job_id]["progress"] = 90
        jobs[job_id]["step"] = "uploading"

        # Step 3: Upload VRM to avatar-service
        vrm_data = vrm_path.read_bytes()
        result = await _upload_vrm_to_avatar_service(
            name=name,
            description=description,
            vrm_data=vrm_data,
        )

        jobs[job_id]["progress"] = 100
        jobs[job_id]["status"] = "completed"
        jobs[job_id]["result"] = result
        jobs[job_id]["vrm_url"] = result.get("preview_url")

        # Reload Ollama model
        await _reload_ollama()

        return {"job_id": job_id, "status": "completed", "avatar": result}

    except Exception as e:
        jobs[job_id]["status"] = "failed"
        jobs[job_id]["error"] = str(e)
        # Reload Ollama even on failure
        await _reload_ollama()
        raise HTTPException(500, f"Generation failed: {e}")


@app.get("/jobs/{job_id}")
async def get_job(job_id: str):
    """Check job status."""
    job = jobs.get(job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    return {"job_id": job_id, **job}


async def _run_triposr(
    photo_path: Path,
    output_dir: Path,
    mc_resolution: int = 256,
    bake_texture: bool = True,
    texture_resolution: int = 512,
) -> Optional[Path]:
    """Run TripoSR CLI to generate GLB from photo."""
    cmd = [
        "xvfb-run", "-a",
        "python", "run.py",
        str(photo_path),
        "--output-dir", str(output_dir),
        "--model-save-format", "glb",
        "--mc-resolution", str(mc_resolution),
        "--device", "cuda:0",
        "--chunk-size", "4096",
    ]

    if bake_texture:
        cmd.extend(["--bake-texture", "--texture-resolution", str(texture_resolution)])

    env = os.environ.copy()
    env["HF_HOME"] = str(CACHE_DIR / "huggingface")
    env["TORCH_HOME"] = str(CACHE_DIR / "torch")
    env["DISPLAY"] = ":99"

    proc = await asyncio.create_subprocess_exec(
        *cmd,
        cwd=TRIPOSR_DIR,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
        env=env,
    )
    stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=300)

    stdout_text = stdout.decode()[-1000:] if stdout else ""
    stderr_text = stderr.decode()[-1000:] if stderr else ""

    print(f"[VRM] TripoSR returncode={proc.returncode}")
    print(f"[VRM] TripoSR stdout: {stdout_text}")
    print(f"[VRM] TripoSR stderr: {stderr_text}")

    if proc.returncode != 0:
        raise Exception(f"TripoSR failed (rc={proc.returncode}): {stderr_text[-500:] or stdout_text[-500:]}")

    # Find the generated GLB file
    for f in output_dir.rglob("*.glb"):
        return f

    # Also check for mesh.glb in subdirectories
    for f in output_dir.rglob("mesh.glb"):
        return f

    raise Exception("No GLB file found in output")


async def _fix_glb(glb_path: Path) -> Path:
    """Fix GLB file: trimesh 4.0.5 truncates JSON to 1000 bytes.
    
    Load the broken GLB via trimesh (which can still parse it) 
    and re-export as a valid GLB.
    """
    fixed_path = glb_path.parent / "mesh_fixed.glb"
    
    cmd = [
        "python3", "-c",
        f"""
import trimesh
mesh = trimesh.load('{glb_path}', force='mesh')
print(f"Loaded mesh: {{len(mesh.vertices)}} vertices, {{len(mesh.faces)}} faces")
mesh.export('{fixed_path}', file_type='glb')
print(f"Exported fixed GLB to {fixed_path}")
"""
    ]
    
    proc = await asyncio.create_subprocess_exec(
        *cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=60)
    
    stdout_text = stdout.decode() if stdout else ""
    stderr_text = stderr.decode() if stderr else ""
    print(f"[VRM] Fix GLB stdout: {stdout_text}")
    if stderr_text:
        print(f"[VRM] Fix GLB stderr: {stderr_text}")
    
    if proc.returncode != 0:
        print(f"[VRM] Fix GLB failed, using original: {stderr_text}")
        return glb_path
    
    if fixed_path.exists():
        return fixed_path
    return glb_path


async def _run_blender_glb_to_vrm(glb_path: Path, vrm_path: Path, enable_rig: bool = True):
    """Run Blender headless to convert GLB to VRM with optional rigging."""
    script_path = Path(__file__).parent / "scripts" / "glb_to_vrm.py"

    cmd = [
        BLENDER_PATH, "-b",
        "-P", str(script_path),
        "--", str(glb_path), str(vrm_path),
    ]
    if enable_rig:
        cmd.append("--rig")

    proc = await asyncio.create_subprocess_exec(
        *cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=180)

    stdout_text = stdout.decode()[-2000:] if stdout else ""
    stderr_text = stderr.decode()[-2000:] if stderr else ""
    print(f"[VRM] Blender stdout: {stdout_text}")
    print(f"[VRM] Blender stderr: {stderr_text}")

    if proc.returncode != 0:
        raise Exception(f"Blender GLB→VRM failed (rc={proc.returncode}): {stderr_text[-500:]}")


async def _upload_vrm_to_avatar_service(
    name: str,
    description: str,
    vrm_data: bytes,
) -> dict:
    """Upload generated VRM to avatar-service."""
    url = f"{AVATAR_SERVICE_URL}/api/v1/avatars/vrm/upload"

    async with httpx.AsyncClient(timeout=60) as client:
        resp = await client.post(
            url,
            data={"name": name, "description": description},
            files={"file": ("avatar.vrm", vrm_data, "model/gltf-binary")},
            headers={"X-Internal-Token": INTERNAL_TOKEN},
        )
        resp.raise_for_status()
        return resp.json()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8010)
