from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, Field


class ModelLoadRequest(BaseModel):
    model_id: str = Field(..., min_length=1)
    model_name: str = "gpt2"
    model_path: str | None = None

    device: Literal["cpu", "cuda", "auto"] = "auto"
    dtype: Literal[
        "float32",
        "float16",
        "bfloat16"
    ] = "float32"

    tensor_parallel_size: int = Field(default=1, ge=1)
    trust_remote_code: bool = False


class ModelInfo(BaseModel):
    model_id: str
    model_name: str
    model_path: str | None = None

    status: Literal[
        "loading",
        "loaded",
        "unloaded",
        "failed"
    ] = "unloaded"

    device: str = "cpu"
    dtype: str = "float32"
    tensor_parallel_size: int = 1

    loaded_at: datetime | None = None
    memory_usage_mb: float = 0.0


class ModelResponse(BaseModel):
    success: bool
    message: str
    model: ModelInfo | None = None

    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )