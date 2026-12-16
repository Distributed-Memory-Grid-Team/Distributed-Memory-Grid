import asyncio
import time
import uuid
from collections import deque
from typing import Any, Dict, Optional


class RequestQueue:
    """
    Asynchronous queue for inference requests.
    """

    def __init__(self, max_size: int = 1000):
        self.max_size = max_size
        self.queue = asyncio.Queue(maxsize=max_size)
        self.pending = {}
        self.completed = 0
        self.rejected = 0

    async def add_request(
        self,
        prompt: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> str:

        request_id = str(uuid.uuid4())

        request = {
            "request_id": request_id,
            "prompt": prompt,
            "metadata": metadata or {},
            "created_at": time.time(),
            "status": "PENDING",
        }

        try:
            self.queue.put_nowait(request)
        except asyncio.QueueFull:
            self.rejected += 1
            raise RuntimeError("Inference request queue is full.")

        self.pending[request_id] = request

        return request_id

    async def get_request(self):
        request = await self.queue.get()

        request["status"] = "PROCESSING"

        return request

    def mark_completed(self, request_id: str):
        request = self.pending.pop(request_id, None)

        if request:
            request["status"] = "COMPLETED"
            self.completed += 1

    def mark_failed(self, request_id: str):
        request = self.pending.pop(request_id, None)

        if request:
            request["status"] = "FAILED"

    def get_status(self):
        return {
            "queue_size": self.queue.qsize(),
            "pending_requests": len(self.pending),
            "completed_requests": self.completed,
            "rejected_requests": self.rejected,
            "max_size": self.max_size,
        }