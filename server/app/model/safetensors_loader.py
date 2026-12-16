import os
from typing import Dict, Optional

import torch
from safetensors import safe_open
from safetensors.torch import load_file


class SafeTensorsLoader:
    """
    Loads model weights stored in the Safetensors format.

    Supports individual .safetensors files and indexed model
    directories containing model.safetensors.index.json.
    """

    def __init__(self, device: str = "cpu"):
        self.device = device

    def load_file(self, file_path: str) -> Dict[str, torch.Tensor]:
        if not os.path.isfile(file_path):
            raise FileNotFoundError(
                f"Safetensors file not found: {file_path}"
            )

        if not file_path.endswith(".safetensors"):
            raise ValueError("Expected a .safetensors file.")

        return load_file(
            file_path,
            device=self.device,
        )

    def load_directory(self, directory: str):
        if not os.path.isdir(directory):
            raise NotADirectoryError(directory)

        index_path = os.path.join(
            directory,
            "model.safetensors.index.json",
        )

        if os.path.isfile(index_path):
            import json

            with open(index_path, "r", encoding="utf-8") as file:
                index = json.load(file)

            weight_map = index.get("weight_map", {})
            shard_files = sorted(set(weight_map.values()))

            weights = {}

            for shard_name in shard_files:
                shard_path = os.path.join(directory, shard_name)

                if not os.path.isfile(shard_path):
                    raise FileNotFoundError(shard_path)

                shard = self.load_file(shard_path)
                weights.update(shard)

            return weights

        safetensors_files = [
            name
            for name in os.listdir(directory)
            if name.endswith(".safetensors")
        ]

        if not safetensors_files:
            raise FileNotFoundError(
                f"No Safetensors files found in {directory}"
            )

        weights = {}

        for filename in sorted(safetensors_files):
            shard = self.load_file(
                os.path.join(directory, filename)
            )

            duplicate_keys = weights.keys() & shard.keys()

            if duplicate_keys:
                raise ValueError(
                    f"Duplicate tensor keys found: {duplicate_keys}"
                )

            weights.update(shard)

        return weights

    def get_tensor_names(self, file_path: str):
        if not os.path.isfile(file_path):
            raise FileNotFoundError(file_path)

        with safe_open(
            file_path,
            framework="pt",
            device=self.device,
        ) as file:
            return list(file.keys())

    def load_tensor(
        self,
        file_path: str,
        tensor_name: str,
    ) -> torch.Tensor:

        if not os.path.isfile(file_path):
            raise FileNotFoundError(file_path)

        with safe_open(
            file_path,
            framework="pt",
            device=self.device,
        ) as file:

            if tensor_name not in file.keys():
                raise KeyError(
                    f"Tensor '{tensor_name}' not found."
                )

            return file.get_tensor(tensor_name)