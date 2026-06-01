"""Model manager: auto-download, create custom models."""
from typing import AsyncIterator, Dict, List, Optional

from core.config import settings
from core.logging import get_logger
from services.ollama_client import OllamaClient

logger = get_logger(__name__)


# ===========================
# Modelfiles
# ===========================
CONSULTANT_MODELFILE = f"""FROM {settings.DEFAULT_MODEL}

# System prompt
SYSTEM \"\"\"{settings.SYSTEM_PROMPT}\"\"\"

# Parameters
PARAMETER temperature {settings.LLM_TEMPERATURE}
PARAMETER top_p {settings.LLM_TOP_P}
PARAMETER top_k {settings.LLM_TOP_K}
PARAMETER num_ctx {settings.LLM_CONTEXT_LENGTH}
PARAMETER repeat_penalty {settings.LLM_REPEAT_PENALTY}
PARAMETER num_gpu {settings.LLM_GPU_LAYERS}

# Stop tokens
PARAMETER stop "<|im_end|>"
PARAMETER stop "<|endoftext|>"
PARAMETER stop "</s>"

# Template (Llama 3 chat template)
TEMPLATE \"\"\"<|begin_of_text|><|start_header_id|>system<|end_header_id|>

{{{{ .System }}}}<|eot_id|><|start_header_id|>user<|end_header_id|>

{{{{ .Prompt }}}}<|eot_id|><|start_header_id|>assistant<|end_header_id|>

{{{{ .Response }}}}<|eot_id|>
\"\"\"
"""

CONSULTANT_BACKUP_MODELFILE = f"""FROM {settings.FALLBACK_MODEL}

SYSTEM \"\"\"{settings.SYSTEM_PROMPT}\"\"\"

PARAMETER temperature {settings.LLM_TEMPERATURE}
PARAMETER num_ctx {settings.LLM_CONTEXT_LENGTH}
PARAMETER repeat_penalty {settings.LLM_REPEAT_PENALTY}

TEMPLATE \"\"\"<s>[INST] {{{{ .System }}}}

{{{{ .Prompt }}}} [/INST]{{{{ .Response }}}}</s>
\"\"\"
"""


class ModelManager:
    """Manages LLM models: download, create, load."""

    def __init__(self, ollama: OllamaClient):
        self.ollama = ollama

    async def ensure_model_ready(
        self,
        model: Optional[str] = None,
    ) -> str:
        """Ensure model is ready. Returns model name to use."""
        model = model or settings.CUSTOM_MODEL_NAME

        # Check if custom model exists
        if self._model_exists(model):
            logger.info("model_already_exists", model=model)
            return model

        # Check if base model exists
        base_model = settings.DEFAULT_MODEL
        if not self._model_exists(base_model):
            logger.info("pulling_base_model", model=base_model)
            async for progress in self.ollama.pull_model(base_model):
                logger.debug("pull_progress", **progress)
            logger.info("base_model_pulled", model=base_model)

        # Create custom model
        if settings.AUTO_CREATE_CUSTOM:
            logger.info("creating_custom_model", model=model)
            modelfile = self._get_modelfile(model)
            async for progress in self.ollama.create_model(model, modelfile):
                logger.debug("create_progress", **progress)
            logger.info("custom_model_created", model=model)

        return model

    async def ensure_fallback_model(self) -> None:
        """Ensure fallback model is downloaded."""
        if not settings.PULL_FALLBACK:
            return

        fallback = settings.FALLBACK_MODEL
        if not self._model_exists(fallback):
            logger.info("pulling_fallback_model", model=fallback)
            async for progress in self.ollama.pull_model(fallback):
                logger.debug("pull_progress", **progress)
            logger.info("fallback_model_pulled", model=fallback)

        # Create backup custom model
        backup_name = f"{settings.CUSTOM_MODEL_NAME}-backup"
        if not self._model_exists(backup_name):
            logger.info("creating_backup_model", model=backup_name)
            async for progress in self.ollama.create_model(
                backup_name,
                CONSULTANT_BACKUP_MODELFILE,
            ):
                logger.debug("create_progress", **progress)

    async def ensure_embedding_model(self) -> None:
        """Ensure embedding model is downloaded."""
        model = settings.EMBEDDING_MODEL
        if not self._model_exists(model):
            logger.info("pulling_embedding_model", model=model)
            async for progress in self.ollama.pull_model(model):
                logger.debug("pull_progress", **progress)
            logger.info("embedding_model_pulled", model=model)

    async def preload_default(self) -> None:
        """Preload default model into GPU memory."""
        if settings.PRELOAD_MODEL:
            try:
                await self.ollama.preload_model(settings.CUSTOM_MODEL_NAME)
            except Exception as e:
                logger.warning("preload_failed", error=str(e))

    def _model_exists(self, model: str) -> bool:
        """Check if model exists (synchronous check cached)."""
        # This will be implemented with async version
        return False  # Will be checked async

    def _get_modelfile(self, model: str) -> str:
        """Get Modelfile for model."""
        if "backup" in model:
            return CONSULTANT_BACKUP_MODELFILE
        return CONSULTANT_MODELFILE

    async def get_model_info(self, model: str) -> Dict:
        """Get detailed model info."""
        return await self.ollama.show_model(model)

    async def list_local_models(self) -> List[Dict]:
        """List all local models."""
        return await self.ollama.list_models()

    async def delete_model(self, model: str) -> bool:
        """Delete a model."""
        return await self.ollama.delete_model(model)

    async def copy_model(self, source: str, destination: str) -> bool:
        """Copy a model."""
        return await self.ollama.copy_model(source, destination)


# Helper for sync check (will be called from async context)
async def model_exists_async(ollama: OllamaClient, model: str) -> bool:
    """Async check if model exists."""
    try:
        models = await ollama.list_models()
        return any(m.get("name", "").startswith(model) for m in models)
    except Exception:
        return False
