import asyncio
import time
import uuid
from typing import Any, Dict, Optional

from .token_generator import TokenGenerator
from .request_manager import RequestManager


class InferenceEngine:
    """
    Coordinates model inference and request execution.

    A model object can be supplied directly or loaded later.
    The model must expose a compatible generate() method.
    """

    def __init__(
        self,
        model: Optional[Any] = None,
        tokenizer: Optional[Any] = None,
        max_concurrent_requests: int = 4,
    ):
        self.model = model
        self.tokenizer = tokenizer
        self.token_generator = TokenGenerator(model, tokenizer)
        self.request_manager = RequestManager(
            max_concurrent_requests=max_concurrent_requests
        )
        self.model_id = None
        self.is_loaded = model is not None

    def load_model(self, model, tokenizer=None, model_id="default"):
        self.model = model
        self.tokenizer = tokenizer
        self.model_id = model_id
        self.is_loaded = True

        self.token_generator.set_model(model, tokenizer)

        return {
            "success": True,
            "model_id": model_id,
            "message": "Model loaded successfully",
        }

    def unload_model(self):
        self.model = None
        self.tokenizer = None
        self.model_id = None
        self.is_loaded = False
        self.token_generator.set_model(None, None)

        return {"success": True, "message": "Model unloaded"}

    async def generate(
        self,
        prompt: str,
        model: Optional[str] = None,
        max_tokens: int = 100,
        temperature: float = 0.7,
        top_p: float = 0.9,
        request_id: Optional[str] = None,
    ) -> Dict[str, Any]:

        if not self.is_loaded or self.model is None:
            raise RuntimeError(
                "No model is loaded. Load a model before running inference."
            )

        request_id = request_id or str(uuid.uuid4())

        request = {
            "request_id": request_id,
            "prompt": prompt,
            "model": model or self.model_id or "default",
            "max_tokens": max_tokens,
            "temperature": temperature,
            "top_p": top_p,
        }

        async with self.request_manager.request_slot():
            start_time = time.perf_counter()

            result = await asyncio.to_thread(
                self.token_generator.generate,
                prompt,
                max_tokens,
                temperature,
                top_p,
            )

            latency_ms = (time.perf_counter() - start_time) * 1000

        response = {
            "request_id": request_id,
            "model": request["model"],
            "prompt": prompt,
            "generated_text": result["generated_text"],
            "prompt_tokens": result["prompt_tokens"],
            "generated_tokens": result["generated_tokens"],
            "latency_ms": round(latency_ms, 3),
            "finish_reason": result["finish_reason"],
            "success": True,
        }

        return response

    async def stream_generate(
        self,
        prompt: str,
        max_tokens: int = 100,
        temperature: float = 0.7,
        top_p: float = 0.9,
    ):
        """
        Streams generated text in chunks.

        This is chunk streaming of a completed generation result.
        For true token-by-token streaming, connect a model backend
        that exposes an incremental token iterator.
        """

        result = await self.generate(
            prompt=prompt,
            max_tokens=max_tokens,
            temperature=temperature,
            top_p=top_p,
        )

        text = result["generated_text"]

        for word in text.split():
            yield word + " "

    def get_status(self):
        return {
            "is_loaded": self.is_loaded,
            "model_id": self.model_id,
            "active_requests": self.request_manager.active_requests,
            "max_concurrent_requests": (
                self.request_manager.max_concurrent_requests
            ),
        }