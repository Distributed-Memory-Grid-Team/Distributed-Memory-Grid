import gc
from typing import Dict, Optional

import torch


class WeightManager:
    """
    Manages model weights in memory.

    Provides registration, lookup, replacement, removal,
    memory reporting, and optional CPU offloading.
    """

    def __init__(self):
        self.weights: Dict[str, Dict[str, torch.Tensor]] = {}

    def register(
        self,
        model_id: str,
        state_dict: Dict[str, torch.Tensor],
        replace: bool = False,
    ):
        if model_id in self.weights and not replace:
            raise ValueError(
                f"Weights for '{model_id}' are already registered."
            )

        if not isinstance(state_dict, dict):
            raise TypeError("state_dict must be a dictionary.")

        for name, tensor in state_dict.items():
            if not isinstance(tensor, torch.Tensor):
                raise TypeError(
                    f"Weight '{name}' is not a PyTorch tensor."
                )

        self.weights[model_id] = state_dict

        return {
            "model_id": model_id,
            "tensor_count": len(state_dict),
            "success": True,
        }

    def get(self, model_id: str):
        return self.weights.get(model_id)

    def get_tensor(
        self,
        model_id: str,
        tensor_name: str,
    ) -> Optional[torch.Tensor]:

        state_dict = self.get(model_id)

        if state_dict is None:
            return None

        return state_dict.get(tensor_name)

    def remove(self, model_id: str):
        removed = self.weights.pop(model_id, None)

        if removed is not None:
            del removed
            gc.collect()

            if torch.cuda.is_available():
                torch.cuda.empty_cache()

            return True

        return False

    def move_to_device(self, model_id: str, device: str):
        state_dict = self.get(model_id)

        if state_dict is None:
            raise KeyError(f"Unknown model: {model_id}")

        self.weights[model_id] = {
            name: tensor.to(device)
            for name, tensor in state_dict.items()
        }

        return True

    def move_to_cpu(self, model_id: str):
        return self.move_to_device(model_id, "cpu")

    def get_memory_usage(self, model_id: str):
        state_dict = self.get(model_id)

        if state_dict is None:
            raise KeyError(f"Unknown model: {model_id}")

        total_bytes = sum(
            tensor.numel() * tensor.element_size()
            for tensor in state_dict.values()
        )

        return {
            "model_id": model_id,
            "memory_bytes": total_bytes,
            "memory_mb": round(total_bytes / (1024 ** 2), 2),
            "tensor_count": len(state_dict),
        }

    def list_models(self):
        return list(self.weights.keys())