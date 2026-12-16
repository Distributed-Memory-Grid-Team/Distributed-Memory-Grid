from datetime import datetime, timezone
from typing import Any

from pydantic import BaseModel, Field


class InferenceRequest(BaseModel):
    prompt: str = Field(..., min_length=1, max_length=10000)

    model_id: str = "gpt2"

    max_tokens: int = Field(default=512, ge=1, le=8192)
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)

    top_p: float = Field(default=0.9, gt=0.0, le=1.0)
    top_k: int = Field(default=50, ge=0)

    stream: bool = False

    request_metadata: dict[str, Any] = Field(
        default_factory=dict
    )


class InferenceResponse(BaseModel):
    request_id: str
    model_id: str

    generated_text: str

    prompt_tokens: int = 0
    generated_tokens: int = 0

    latency_ms: float = 0.0
    tokens_per_second: float = 0.0

    worker_ids: list[str] = Field(default_factory=list)

    finish_reason: str = "stop"

    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )


class TokenResponse(BaseModel):
    request_id: str
    token: str
    token_id: int | None = None
    is_final: bool = False

    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )