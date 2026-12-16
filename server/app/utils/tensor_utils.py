from typing import Any

import torch


class TensorUtils:

    @staticmethod
    def get_device() -> torch.device:
        return torch.device(
            "cuda" if torch.cuda.is_available() else "cpu"
        )

    @staticmethod
    def create_tensor(
        data: Any,
        dtype: torch.dtype | None = None,
        device: str | torch.device | None = None,
    ) -> torch.Tensor:

        tensor = torch.tensor(data, dtype=dtype)

        if device is not None:
            tensor = tensor.to(device)

        return tensor

    @staticmethod
    def split_tensor(
        tensor: torch.Tensor,
        num_shards: int,
        dim: int = 0,
    ) -> list[torch.Tensor]:

        if num_shards <= 0:
            raise ValueError("num_shards must be greater than zero.")

        if tensor.ndim == 0:
            raise ValueError("Cannot split a scalar tensor.")

        if dim < -tensor.ndim or dim >= tensor.ndim:
            raise ValueError("Invalid tensor dimension.")

        return list(torch.tensor_split(tensor, num_shards, dim=dim))

    @staticmethod
    def merge_tensors(
        tensors: list[torch.Tensor],
        dim: int = 0,
    ) -> torch.Tensor:

        if not tensors:
            raise ValueError("At least one tensor is required.")

        return torch.cat(tensors, dim=dim)

    @staticmethod
    def move_to_device(
        tensor: torch.Tensor,
        device: str | torch.device | None = None,
    ) -> torch.Tensor:

        target = device or TensorUtils.get_device()
        return tensor.to(target)

    @staticmethod
    def get_tensor_size_mb(tensor: torch.Tensor) -> float:
        size_bytes = tensor.numel() * tensor.element_size()
        return round(size_bytes / (1024 ** 2), 4)

    @staticmethod
    def get_tensor_info(tensor: torch.Tensor) -> dict:
        return {
            "shape": list(tensor.shape),
            "dtype": str(tensor.dtype),
            "device": str(tensor.device),
            "num_elements": tensor.numel(),
            "size_mb": TensorUtils.get_tensor_size_mb(tensor),
            "requires_grad": tensor.requires_grad,
        }

    @staticmethod
    def synchronize(device: str | torch.device | None = None) -> None:
        target = torch.device(device) if device else TensorUtils.get_device()

        if target.type == "cuda" and torch.cuda.is_available():
            torch.cuda.synchronize(target)

    @staticmethod
    def clear_gpu_cache() -> None:
        if torch.cuda.is_available():
            torch.cuda.empty_cache()

    @staticmethod
    def get_gpu_memory() -> dict:
        if not torch.cuda.is_available():
            return {
                "available": False,
                "devices": [],
            }

        devices = []

        for index in range(torch.cuda.device_count()):
            devices.append({
                "device_id": index,
                "name": torch.cuda.get_device_name(index),
                "allocated_mb": round(
                    torch.cuda.memory_allocated(index) / (1024 ** 2), 2
                ),
                "reserved_mb": round(
                    torch.cuda.memory_reserved(index) / (1024 ** 2), 2
                ),
            })

        return {
            "available": True,
            "devices": devices,
        }