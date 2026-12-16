import inspect
import time
import uuid

from app.core.logging import logger
from app.core.exceptions import (
    InferenceException,
    ModelNotFoundException,
)
from app.schemas.inference_schema import (
    InferenceRequest,
    InferenceResponse,
)


class InferenceService:
    """Coordinates inference requests and generation."""

    def __init__(self, inference_engine=None, model_service=None):
        self.inference_engine = inference_engine
        self.model_service = model_service

    def set_dependencies(
        self,
        inference_engine=None,
        model_service=None,
    ):
        if inference_engine is not None:
            self.inference_engine = inference_engine

        if model_service is not None:
            self.model_service = model_service

    async def generate(
        self,
        request: InferenceRequest,
    ) -> InferenceResponse:

        if self.inference_engine is None:
            raise InferenceException(
                "Inference engine has not been initialized."
            )

        request_id = str(uuid.uuid4())
        start_time = time.perf_counter()

        logger.info(
            "Inference request started: %s",
            request_id,
        )

        try:
            result = self.inference_engine.generate(
                prompt=request.prompt,
                max_tokens=request.max_tokens,
                temperature=request.temperature,
                model=request.model_id,
            )

            if inspect.isawaitable(result):
                result = await result

            latency = (time.perf_counter() - start_time) * 1000

            if isinstance(result, dict):
                generated_text = (
                    result.get("generated_text")
                    or result.get("response")
                    or result.get("text")
                    or ""
                )

                prompt_tokens = result.get("prompt_tokens", 0)
                generated_tokens = result.get("generated_tokens", 0)
                worker_ids = result.get("worker_ids", [])
                finish_reason = result.get("finish_reason", "stop")

            else:
                generated_text = str(result)
                prompt_tokens = 0
                generated_tokens = 0
                worker_ids = []
                finish_reason = "stop"

            tokens_per_second = (
                generated_tokens / (latency / 1000)
                if latency > 0 else 0.0
            )

            logger.info(
                "Inference completed: %s in %.2f ms",
                request_id,
                latency,
            )

            return InferenceResponse(
                request_id=request_id,
                model_id=request.model_id,
                generated_text=generated_text,
                prompt_tokens=prompt_tokens,
                generated_tokens=generated_tokens,
                latency_ms=round(latency, 3),
                tokens_per_second=round(tokens_per_second, 3),
                worker_ids=worker_ids,
                finish_reason=finish_reason,
            )

        except Exception as exc:
            logger.exception(
                "Inference failed: %s",
                request_id,
            )

            if isinstance(exc, (InferenceException, ModelNotFoundException)):
                raise

            raise InferenceException(str(exc)) from exc