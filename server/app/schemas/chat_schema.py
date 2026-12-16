from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, Field, ConfigDict


class ChatMessage(BaseModel):
    role: Literal["system", "user", "assistant"]
    content: str = Field(..., min_length=1)


class ChatRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "prompt": "Explain distributed computing.",
                "model": "gpt2",
                "max_tokens": 256,
                "temperature": 0.7,
                "stream": False
            }
        }
    )

    prompt: str = Field(..., min_length=1, max_length=10000)
    model: str = "gpt2"
    messages: list[ChatMessage] = Field(default_factory=list)
    max_tokens: int = Field(default=512, ge=1, le=8192)
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    stream: bool = False


class ChatResponse(BaseModel):
    request_id: str
    response: str
    model: str
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    finish_reason: str = "stop"
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )