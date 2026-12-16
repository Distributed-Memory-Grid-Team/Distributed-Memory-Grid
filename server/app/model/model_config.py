from dataclasses import dataclass, field
from typing import Optional, Dict, Any


@dataclass
class ModelConfig:
    model_id: str = "gpt2"
    model_name: Optional[str] = None
    model_path: Optional[str] = None

    device: str = "cpu"
    torch_dtype: str = "float32"

    max_length: int = 2048
    max_new_tokens: int = 256

    temperature: float = 0.7
    top_p: float = 0.9

    trust_remote_code: bool = False
    local_files_only: bool = False

    use_safetensors: bool = True
    low_cpu_mem_usage: bool = True

    tensor_parallel_size: int = 1
    num_shards: int = 1

    extra_config: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        if not self.model_id:
            raise ValueError("model_id cannot be empty")

        if self.max_length < 1:
            raise ValueError("max_length must be positive")

        if self.max_new_tokens < 1:
            raise ValueError("max_new_tokens must be positive")

        if self.temperature < 0:
            raise ValueError("temperature cannot be negative")

        if not 0 < self.top_p <= 1:
            raise ValueError("top_p must be between 0 and 1")

        if self.tensor_parallel_size < 1:
            raise ValueError("tensor_parallel_size must be positive")

        if self.num_shards < 1:
            raise ValueError("num_shards must be positive")

    def to_dict(self):
        return {
            "model_id": self.model_id,
            "model_name": self.model_name,
            "model_path": self.model_path,
            "device": self.device,
            "torch_dtype": self.torch_dtype,
            "max_length": self.max_length,
            "max_new_tokens": self.max_new_tokens,
            "temperature": self.temperature,
            "top_p": self.top_p,
            "trust_remote_code": self.trust_remote_code,
            "local_files_only": self.local_files_only,
            "use_safetensors": self.use_safetensors,
            "low_cpu_mem_usage": self.low_cpu_mem_usage,
            "tensor_parallel_size": self.tensor_parallel_size,
            "num_shards": self.num_shards,
            "extra_config": self.extra_config,
        }

    @classmethod
    def from_dict(cls, data):
        return cls(**data)