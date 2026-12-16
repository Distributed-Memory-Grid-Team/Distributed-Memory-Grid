import time
import asyncio
from collections import deque
from typing import Any


class PerformanceMonitor:
    def __init__(self, history_size: int = 1000):
        self.history = deque(maxlen=history_size)
        self.total_requests = 0
        self.successful_requests = 0
        self.failed_requests = 0
        self.total_tokens = 0
        self.total_latency_ms = 0.0
        self.lock = asyncio.Lock()

    async def record_request(
        self,
        latency_ms: float,
        prompt_tokens: int = 0,
        generated_tokens: int = 0,
        success: bool = True,
        model_id: str | None = None,
        request_id: str | None = None,
    ) -> dict[str, Any]:

        async with self.lock:
            record = {
                "timestamp": time.time(),
                "request_id": request_id,
                "model_id": model_id,
                "latency_ms": max(0.0, float(latency_ms)),
                "prompt_tokens": max(0, int(prompt_tokens)),
                "generated_tokens": max(0, int(generated_tokens)),
                "success": bool(success),
            }

            self.history.append(record)

            self.total_requests += 1
            self.total_latency_ms += record["latency_ms"]
            self.total_tokens += record["generated_tokens"]

            if success:
                self.successful_requests += 1
            else:
                self.failed_requests += 1

            return record

    async def get_summary(self) -> dict[str, Any]:
        async with self.lock:
            average_latency = (
                self.total_latency_ms / self.total_requests
                if self.total_requests else 0.0
            )

            success_rate = (
                self.successful_requests / self.total_requests * 100
                if self.total_requests else 0.0
            )

            recent = list(self.history)

            recent_latencies = [
                item["latency_ms"] for item in recent
            ]

            return {
                "total_requests": self.total_requests,
                "successful_requests": self.successful_requests,
                "failed_requests": self.failed_requests,
                "success_rate_percent": round(success_rate, 2),
                "average_latency_ms": round(average_latency, 2),
                "total_generated_tokens": self.total_tokens,
                "recent_requests": len(recent),
                "recent_average_latency_ms": round(
                    sum(recent_latencies) / len(recent_latencies), 2
                ) if recent_latencies else 0.0,
            }

    async def get_history(self, limit: int = 100) -> list[dict[str, Any]]:
        async with self.lock:
            limit = max(1, min(limit, len(self.history)))
            return list(self.history)[-limit:]

    async def reset(self) -> None:
        async with self.lock:
            self.history.clear()
            self.total_requests = 0
            self.successful_requests = 0
            self.failed_requests = 0
            self.total_tokens = 0
            self.total_latency_ms = 0.0


class PerformanceTimer:
    def __init__(self):
        self.start_time = None

    def start(self):
        self.start_time = time.perf_counter()
        return self

    def stop(self) -> float:
        if self.start_time is None:
            raise RuntimeError("Timer has not been started.")

        elapsed = time.perf_counter() - self.start_time
        self.start_time = None

        return round(elapsed * 1000, 3)