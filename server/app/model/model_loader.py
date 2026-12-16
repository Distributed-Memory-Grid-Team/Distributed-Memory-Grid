import gc
from typing import Optional

import torch
from transformers import AutoModelForCausalLM

from .model_config import ModelConfig
from .model_registry import ModelRegistry
from .tokenizer import TokenizerManager
from .safetensors_loader import SafeTensorsLoader
from .weight_manager import WeightManager


class ModelLoader:
    """
    Loads and manages Hugging Face causal language models.

    This loader supports standard single-process model loading.
    It does not automatically distribute model layers across
    multiple worker machines.
    """

    def __init__(
        self,
        registry: Optional[ModelRegistry] = None,
        tokenizer_manager: Optional[TokenizerManager] = None,
        weight_manager: Optional[WeightManager] = None,
    ):
        self.registry = registry or ModelRegistry()
        self.tokenizer_manager = (
            tokenizer_manager or TokenizerManager()
        )
        self.weight_manager = weight_manager or WeightManager()

        self.safetensors_loader = SafeTensorsLoader(
            device="cpu"
        )

    def _resolve_dtype(self, dtype_name: str):
        dtype_map = {
            "float32": torch.float32,
            "float16": torch.float16,
            "bfloat16": torch.bfloat16,
        }

        if dtype_name not in dtype_map:
            raise ValueError(
                f"Unsupported torch dtype: {dtype_name}"
            )

        return dtype_map[dtype_name]

    def load_model(self, config: ModelConfig):
        model_id = config.model_id

        if self.registry.is_loaded(model_id):
            return self.registry.get(model_id)

        source = config.model_path or config.model_id
        dtype = self._resolve_dtype(config.torch_dtype)

        if config.device.startswith("cuda") and not torch.cuda.is_available():
            raise RuntimeError(
                "CUDA was requested, but no CUDA-enabled PyTorch device "
                "is available."
            )

        tokenizer = self.tokenizer_manager.load(
            model_id=model_id,
            model_path=config.model_path,
            trust_remote_code=config.trust_remote_code,
            local_files_only=config.local_files_only,
        )

        try:
            model = AutoModelForCausalLM.from_pretrained(
                source,
                torch_dtype=dtype,
                trust_remote_code=config.trust_remote_code,
                local_files_only=config.local_files_only,
                use_safetensors=config.use_safetensors,
                low_cpu_mem_usage=config.low_cpu_mem_usage,
            )

            model.to(config.device)
            model.eval()

            self.registry.register(
                model_id=model_id,
                model=model,
                tokenizer=tokenizer,
                config=config,
            )

            return model

        except Exception:
            self.tokenizer_manager.unload(model_id)
            raise

    def load_model_from_path(
        self,
        model_path: str,
        model_id: str,
        device: str = "cpu",
        torch_dtype: str = "float32",
    ):
        config = ModelConfig(
            model_id=model_id,
            model_path=model_path,
            device=device,
            torch_dtype=torch_dtype,
            local_files_only=True,
        )

        return self.load_model(config)

    def get_model(self, model_id: str):
        return self.registry.get(model_id)

    def get_tokenizer(self, model_id: str):
        return self.registry.get_tokenizer(model_id)

    def unload_model(self, model_id: str):
        model = self.registry.get(model_id)

        if model is None:
            return False

        self.registry.unregister(model_id)
        self.tokenizer_manager.unload(model_id)
        self.weight_manager.remove(model_id)

        del model
        gc.collect()

        if torch.cuda.is_available():
            torch.cuda.empty_cache()

        return True

    def list_models(self):
        return self.registry.list_models()

    def get_model_info(self, model_id: str):
        return self.registry.get_info(model_id)