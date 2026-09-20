FROM pytorch/pytorch:2.1.0-cuda11.8-cudnn8-devel

ENV DEBIAN_FRONTEND=noninteractive
ENV PYTHONUNBUFFERED=1

# Install system deps for Blender + build tools + xvfb for moderngl
RUN apt-get update && apt-get install -y \
    wget libxi6 libxxf86vm1 libxfixes3 \
    libgl1-mesa-glx libglu1-mesa libxrender1 libsm6 libxext6 \
    libx11-6 libxkbcommon0 libpng-dev \
    git build-essential cmake \
    xvfb \
    && rm -rf /var/lib/apt/lists/*

# Install Blender 4.1
RUN wget -q https://mirror.clarkson.edu/blender/release/Blender4.1/blender-4.1.1-linux-x64.tar.xz \
    && tar -xf blender-4.1.1-linux-x64.tar.xz \
    && mv blender-4.1.1-linux-x64 /opt/blender \
    && rm blender-4.1.1-linux-x64.tar.xz
ENV PATH="/opt/blender:$PATH"
ENV DISPLAY=":99"

# Install TripoSR
RUN git clone https://github.com/VAST-AI-Research/TripoSR.git /workspace/TripoSR
WORKDIR /workspace/TripoSR

# Install dependencies - pin torch to match base image, numpy <2, build torchmcubes
RUN pip install --upgrade setuptools pip \
    && pip install "numpy<2" \
    && pip install -r requirements.txt --no-deps \
    && pip install torch==2.1.0 --index-url https://download.pytorch.org/whl/cu118 2>/dev/null \
    && pip uninstall torchmcubes -y 2>/dev/null; \
    TORCH_CUDA_ARCH_LIST="7.5" pip install --no-cache-dir --no-deps git+https://github.com/tatsy/torchmcubes.git \
    && pip install httpx fastapi uvicorn python-multipart onnxruntime

# Pre-download TripoSR model (optional, saves first-request time)
RUN python -c "from tsr.system import TSR; TSR.from_pretrained('stabilityai/TripoSR')" || true

# App
WORKDIR /workspace/app
COPY main.py .
COPY scripts/ ./scripts/

RUN mkdir -p /workspace/output /workspace/cache

EXPOSE 8010

CMD ["python", "main.py"]
