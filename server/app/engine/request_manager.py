import asyncio
import time
from contextlib import asynccontextmanager
from typing import Dict


class RequestManager:
    """
    Controls concurrent inference requests and tracks request statistics.
    """

    def __init__(self, max_concurrent_requests: int = 4):
        if max_concurrent_requests < 1:
            raise ValueError("max_concurrent_requests must be at least 1")

        self.max_concurrent_requests = max_concurrent_requests
        self.semaphore = asyncio.Semaphore(max_concurrent_requests)

        self.active_requests = 0
        self.total_requests = 0
        self.completed_requests = 0
        self.failed_requests = 0

        self.request_history: Dict[str, dict] = {}

    @asynccontextmanager
    async def request_slot(self):
        await self.semaphore.acquire()

        self.active_requests += 1
        self.total_requests += 1

        started_at = time.time()

        try:
            yield
            self.completed_requests += 1

        except Exception:
            self.failed_requests += 1
            raise

        finally:
            self.active_requests -= 1
            self.semaphore.release()

    def record_request(self, request_id: str, status: str):
        self.request_history[request_id] = {
            "status": status,
            "timestamp": time.time(),
        }

    def get_statistics(self):
        return {
            "active_requests": self.active_requests,
            "total_requests": self.total_requests,
            "completed_requests": self.completed_requests,
            "failed_requests": self.failed_requests,
            "max_concurrent_requests": self.max_concurrent_requests,
        }