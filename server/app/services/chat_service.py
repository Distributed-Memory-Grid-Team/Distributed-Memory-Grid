import inspect
import time
import uuid

from app.core.logging import logger
from app.schemas.chat_schema import ChatRequest, ChatResponse


class ChatService:
    """Handles chat requests and connects them to inference."""

    def __init__(self, inference_engine=None):
        self.inference_engine = inference_engine

    def set_engine(self, inference_engine):
        self.inference_engine = inference_engine

    async def generate_chat(self, request: ChatRequest) -> ChatResponse:
        if self.inference_engine is None:
            raise RuntimeError("Inference engine is not initialized.")

        request_id = str(uuid.uuid4())
        start_time = time.perf_counter()

        logger.info("Chat request received: %s", request_id)

        prompt = request.prompt

        if request.messages:
            prompt = "\n".join(
                f"{message.role}: {message.content}"
                for message in request.messages
            )

        result = self.inference_engine.generate(
            prompt=prompt,
            max_tokens=request.max_tokens,
            temperature=request.temperature,
            model=request.model,
        )

        if inspect.isawaitable(result):
            result = await result

        elapsed = time.perf_counter() - start_time

        if isinstance(result, dict):
            response_text = (
                result.get("generated_text")
                or result.get("response")
                or result.get("text")
                or ""
            )
            prompt_tokens = result.get("prompt_tokens", 0)
            completion_tokens = result.get("generated_tokens", 0)
            finish_reason = result.get("finish_reason", "stop")
        else:
            response_text = str(result)
            prompt_tokens = 0
            completion_tokens = 0
            finish_reason = "stop"

        logger.info(
            "Chat request completed: %s in %.3f seconds",
            request_id,
            elapsed,
        )

        return ChatResponse(
            request_id=request_id,
            response=response_text,
            model=request.model,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=prompt_tokens + completion_tokens,
            finish_reason=finish_reason,
        )