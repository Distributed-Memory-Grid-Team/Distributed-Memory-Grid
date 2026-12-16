import asyncio
import time
from typing import List


class BatchManager:
    """
    Collects pending requests into batches.

    Requests are collected until either max_batch_size is reached
    or max_wait_ms has elapsed.
    """

    def __init__(
        self,
        max_batch_size: int = 8,
        max_wait_ms: int = 20,
    ):
        if max_batch_size < 1:
            raise ValueError("max_batch_size must be at least 1")

        if max_wait_ms < 0:
            raise ValueError("max_wait_ms cannot be negative")

        self.max_batch_size = max_batch_size
        self.max_wait_ms = max_wait_ms

    async def create_batch(self, request_queue) -> List[dict]:
        first_request = await request_queue.get_request()

        batch = [first_request]

        deadline = (
            time.monotonic()
            + self.max_wait_ms / 1000
        )

        while len(batch) < self.max_batch_size:
            remaining = deadline - time.monotonic()

            if remaining <= 0:
                break

            try:
                request = await asyncio.wait_for(
                    request_queue.get_request(),
                    timeout=remaining,
                )

                batch.append(request)

            except asyncio.TimeoutError:
                break

        return batch

    def get_config(self):
        return {
            "max_batch_size": self.max_batch_size,
            "max_wait_ms": self.max_wait_ms,
        }