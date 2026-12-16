import os
from typing import Dict, List

import torch


class ModelSharding:
    """
    Utilities for dividing model tensors into worker-specific shards.

    This class handles tensor partitioning and shard persistence.
    It does not automatically convert an arbitrary model into a
    distributed model; model layers must use the generated shards.
    """

    def __init__(self, num_shards: int = 1):
        if num_shards < 1:
            raise ValueError("num_shards must be at least 1")

        self.num_shards = num_shards

    def shard_tensor(
        self,
        tensor: torch.Tensor,
        dimension: int = 0,
    ) -> List[torch.Tensor]:

        size = tensor.shape[dimension]

        if size % self.num_shards != 0:
            raise ValueError(
                f"Tensor dimension {size} is not divisible "
                f"by {self.num_shards} shards."
            )

        return [
            part.contiguous()
            for part in torch.chunk(
                tensor,
                self.num_shards,
                dim=dimension,
            )
        ]

    def shard_state_dict(
        self,
        state_dict: Dict[str, torch.Tensor],
        dimension: int = 0,
    ) -> List[Dict[str, torch.Tensor]]:
        """
        Splits every state-dict tensor into worker-specific shards.

        All tensors must be divisible along the selected dimension.
        """

        shards = [
            {}
            for _ in range(self.num_shards)
        ]

        for name, tensor in state_dict.items():
            if not isinstance(tensor, torch.Tensor):
                raise TypeError(
                    f"State dictionary value '{name}' is not a tensor."
                )

            tensor_shards = self.shard_tensor(
                tensor,
                dimension=dimension,
            )

            for index, tensor_shard in enumerate(tensor_shards):
                shards[index][name] = tensor_shard

        return shards

    def save_shards(
        self,
        shards: List[Dict[str, torch.Tensor]],
        output_directory: str,
    ):
        os.makedirs(output_directory, exist_ok=True)

        saved_files = []

        for index, shard in enumerate(shards):
            path = os.path.join(
                output_directory,
                f"model_shard_{index}.pt",
            )

            torch.save(shard, path)
            saved_files.append(path)

        return saved_files

    @staticmethod
    def load_shard(path: str, map_location="cpu"):
        if not os.path.isfile(path):
            raise FileNotFoundError(f"Shard not found: {path}")

        return torch.load(
            path,
            map_location=map_location,
            weights_only=True,
        )