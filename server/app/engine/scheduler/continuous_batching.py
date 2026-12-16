import asyncio
from typing import Callable, List, Optional

from .request_queue import RequestQueue
from .batch_manager import BatchManager


class ContinuousBatching:
    """
    Basic continuous-batching scheduler.

    Continuously collects requests and passes each batch to a
    supplied asynchronous batch processor.

    The processor must accept a list of request dictionaries.
    """

    def __init__(
        self,
        processor: Callable,
        max_batch_size: int = 8,
        max_wait_ms: int = 20,
        queue_size: int = 1000,
    ):
        self.processor = processor

        self.request_queue = RequestQueue(
            max_size=queue_size,
        )

        self.batch_manager = BatchManager(
            max_batch_size=max_batch_size,
            max_wait_ms=max_wait_ms,
        )

        self.running = False
        self.scheduler_task: Optional[asyncio.Task] = None

        self.processed_batches = 0
        self.failed_batches = 0

    async def submit(
        self,
        prompt: str,
        metadata: Optional[dict] = None,
    ) -> str:

        return await self.request_queue.add_request(
            prompt=prompt,
            metadata=metadata,
        )

    async def start(self):
        if self.running:
            return

        self.running = True

        self.scheduler_task = asyncio.create_task(
            self._scheduler_loop()
        )

    async def stop(self):
        self.running = False

        if self.scheduler_task:
            self.scheduler_task.cancel()

            try:
                await self.scheduler_task
            except asyncio.CancelledError:
                pass

            self.scheduler_task = None

    async def _scheduler_loop(self):
        while self.running:
            try:
                batch = await self.batch_manager.create_batch(
                    self.request_queue
                )

                if not batch:
                    continue

                try:
                    await self.processor(batch)

                    for request in batch:
                        self.request_queue.mark_completed(
                            request["request_id"]
                        )

                    self.processed_batches += 1

                except Exception:
                    for request in batch:
                        self.request_queue.mark_failed(
                            request["request_id"]
                        )

                    self.failed_batches += 1

            except asyncio.CancelledError:
                raise

            except Exception:
                await asyncio.sleep(0.1)

    def get_status(self):
        return {
            "running": self.running,
            "processed_batches": self.processed_batches,
            "failed_batches": self.failed_batches,
            "queue": self.request_queue.get_status(),
            "batch_config": self.batch_manager.get_config(),
        }