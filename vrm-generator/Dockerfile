FROM pytorch/pytorch:2.1.0-cuda11.8-cudnn8-runtime

ENV DEBIAN_FRONTEND=noninteractive
ENV PYTHONUNBUFFERED=1

# Install system deps for Blender
RUN apt-get update && apt-get install -y \
    wget libxi6 libxxf86vm1 libxfixes3 \
    libgl1-mesa-glx libglu1-mesa libxrender1 libsm6 libxext6 \
    libx11-6 libxkbcommon0 libpng-dev \
    && rm -rf /var/lib/apt/lists/*

# Install Blender 4.1
RUN wget -q https://mirror.clarkson.edu/blender/release/Blender4.1/blender-4.1.1-linux-x64.tar.xz \
    && tar -xf blender-4.1.1-linux-x64.tar.xz \
    && mv blender-4.1.1-linux-x64 /opt/blender \
    && rm blender-4.1.1-linux-x64.tar.xz
ENV PATH="/opt/blender:$PATH"

# Install TripoSR
RUN apt-get update && apt-get install -y git && rm -rf /var/lib/apt/lists/*
RUN git clone https://github.com/VAST-AI-Research/TripoSR.git /workspace/TripoSR
WORKDIR /workspace/TripoSR
RUN pip install --upgrade setuptools pip \
    && pip install -r requirements.txt \
    && pip install httpx fastapi uvicorn

# Pre-download TripoSR model (optional, saves first-request time)
RUN python -c "from tsr.system import TSR; TSR.from_pretrained('stabilityai/TripoSR')" || true

# App
WORKDIR /workspace/app
COPY main.py .
COPY scripts/ ./scripts/

RUN mkdir -p /workspace/output /workspace/cache

EXPOSE 8010

CMD ["python", "main.py"]
