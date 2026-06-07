#!/bin/bash
# llm-service/start.sh
# Init + start Ollama + LLM Service

set -e

echo "======================================"
echo "  LLM Service - Startup"
echo "======================================"

# Start Ollama in background
echo "→ Starting Ollama server..."
nohup ollama serve > /tmp/ollama.log 2>&1 &
OLLAMA_PID=$!
echo "  ✓ Ollama started (PID: $OLLAMA_PID)"

# Configuration
DEFAULT_MODEL=${DEFAULT_MODEL:-llama3.1:8b-instruct-q5_K_M}
FALLBACK_MODEL=${FALLBACK_MODEL:-mistral:7b-instruct-q5_K_M}
CUSTOM_MODEL_NAME=${CUSTOM_MODEL_NAME:-consultant-uk}
EMBEDDING_MODEL=${EMBEDDING_MODEL:-nomic-embed-text}

# ============================================
# 1. Wait for Ollama
# ============================================
echo "→ Waiting for Ollama to be ready..."
MAX_RETRIES=60
RETRY=0
until curl -sf http://localhost:11434/api/tags > /dev/null 2>&1; do
    RETRY=$((RETRY+1))
    if [ $RETRY -ge $MAX_RETRIES ]; then
        echo "  ✗ Ollama not responding after ${MAX_RETRIES} attempts"
        exit 1
    fi
    sleep 2
done
echo "  ✓ Ollama is ready"

# ============================================
# 2. List available models
# ============================================
echo ""
echo "→ Available models:"
ollama list

# ============================================
# 3. Pull base model if needed
# ============================================
if ! ollama list | grep -q "$DEFAULT_MODEL"; then
    echo ""
    echo "→ Pulling base model: $DEFAULT_MODEL (this may take a while)..."
    ollama pull "$DEFAULT_MODEL"
    echo "  ✓ Base model downloaded"
else
    echo ""
    echo "  ✓ Base model $DEFAULT_MODEL already present"
fi

# ============================================
# 4. Pull embedding model
# ============================================
if ! ollama list | grep -q "$EMBEDDING_MODEL"; then
    echo ""
    echo "→ Pulling embedding model: $EMBEDDING_MODEL..."
    ollama pull "$EMBEDDING_MODEL"
    echo "  ✓ Embedding model downloaded"
else
    echo "  ✓ Embedding model $EMBEDDING_MODEL already present"
fi

# ============================================
# 5. Build Modelfile for consultant-uk
# ============================================
echo ""
echo "→ Building custom Modelfile..."

MODELDIR="/tmp/ollama-modelfiles"
mkdir -p "$MODELDIR"

cat > "$MODELDIR/Modelfile" <<EOF
FROM $DEFAULT_MODEL

# System prompt
SYSTEM """Ти - AI консультант університету. Твоя роль допомагати абітурієнтам та їхнім батькам з питаннями вступу, спеціальностей, факультетів, кар'єрних перспектив та документів. Відповідай ввічливо, професійно, українською мовою (якщо не попросили іншу мову). Якщо не знаєш відповіді - чесно скажи про це та запропонуй звернутися до оператора."""

# Parameters
PARAMETER temperature 0.7
PARAMETER top_p 0.9
PARAMETER top_k 40
PARAMETER num_ctx 8192
PARAMETER repeat_penalty 1.1
PARAMETER num_gpu 33

# Stop tokens
PARAMETER stop "<|im_end|>"
PARAMETER stop "<|endoftext|>"
PARAMETER stop "</s>"

# Llama 3 chat template
TEMPLATE """<|begin_of_text|><|start_header_id|>system<|end_header_id|>

{{ .System }}<|eot_id|><|start_header_id|>user<|end_header_id|>

{{ .Prompt }}<|eot_id|><|start_header_id|>assistant<|end_header_id|>

{{ .Response }}<|eot_id|>"""
EOF

# ============================================
# 6. Create custom model
# ============================================
if ! ollama list | grep -q "$CUSTOM_MODEL_NAME"; then
    echo ""
    echo "→ Creating custom model: $CUSTOM_MODEL_NAME..."
    ollama create "$CUSTOM_MODEL_NAME" -f "$MODELDIR/Modelfile"
    echo "  ✓ Custom model created"
else
    echo "  ✓ Custom model $CUSTOM_MODEL_NAME already exists"
fi

# ============================================
# 7. Optional: Backup model
# ============================================
if [ "$PULL_FALLBACK" = "true" ]; then
    if ! ollama list | grep -q "$FALLBACK_MODEL"; then
        echo ""
        echo "→ Pulling fallback model: $FALLBACK_MODEL..."
        ollama pull "$FALLBACK_MODEL"
    fi

    BACKUP_NAME="${CUSTOM_MODEL_NAME}-backup"
    if ! ollama list | grep -q "$BACKUP_NAME"; then
        cat > "$MODELDIR/Modelfile.backup" <<EOF
FROM $FALLBACK_MODEL

SYSTEM """Ти - AI консультант університету. Допомагай абітурієнтам з питаннями вступу та навчання. Відповідай українською мовою, ввічливо та професійно."""

PARAMETER temperature 0.7
PARAMETER num_ctx 8192
PARAMETER repeat_penalty 1.1

TEMPLATE """<s>[INST] {{ .System }}

{{ .Prompt }} [/INST]{{ .Response }}</s>"""
EOF
        echo "→ Creating backup model: $BACKUP_NAME..."
        ollama create "$BACKUP_NAME" -f "$MODELDIR/Modelfile.backup"
    fi
fi

# ============================================
# 8. Preload model
# ============================================
if [ "$PRELOAD_MODEL" = "true" ]; then
    echo ""
    echo "→ Preloading model into GPU memory..."
    curl -sf http://localhost:11434/api/generate \
        -d "{\"model\": \"$CUSTOM_MODEL_NAME\", \"prompt\": \"\", \"keep_alive\": \"-1\"}" \
        > /dev/null 2>&1 || true
    echo "  ✓ Model preloaded"
fi

# ============================================
# 9. GPU status
# ============================================
echo ""
echo "→ GPU Status:"
nvidia-smi --query-gpu=memory.used,memory.total,utilization.gpu \
    --format=csv 2>/dev/null || echo "  No GPU detected"

# ============================================
# 10. Start API
# ============================================
echo ""
echo "======================================"
echo "  Starting LLM API (FastAPI)..."
echo "======================================"
echo ""
echo "API:     http://localhost:8004"
echo "Docs:    http://localhost:8004/docs"
echo "Ollama:  http://localhost:11434"
echo ""
echo "Models:"
ollama list
echo ""

exec python3 -m uvicorn main:app \
    --host "${HOST:-0.0.0.0}" \
    --port "${PORT:-8004}" \
    --workers "${WORKERS:-1}" \
    --log-level "$(echo ${LOG_LEVEL:-info} | tr '[:upper:]' '[:lower:]'),," \
    --no-access-log
