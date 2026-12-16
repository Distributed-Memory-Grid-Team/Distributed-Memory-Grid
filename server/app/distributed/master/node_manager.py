import asyncio
from datetime import datetime, timezone

from app.core.logging import logger


class NodeManager:
    """
    Manages worker node lifecycle and health.
    """

    def __init__(
        self,
        worker_registry,
        heartbeat_timeout: int = 30,
    ):
        self.worker_registry = worker_registry
        self.heartbeat_timeout = heartbeat_timeout
        self._monitor_task = None
        self._running = False

    async def register_node(self, worker):
        return await self.worker_registry.register_worker(worker)

    async def remove_node(self, worker_id: str):
        return await self.worker_registry.remove_worker(worker_id)

    async def get_nodes(self):
        return await self.worker_registry.list_workers()

    async def get_healthy_nodes(self):
        workers = await self.worker_registry.list_workers()

        return [
            worker
            for worker in workers
            if worker.get("status") in ("active", "busy")
        ]

    async def check_node_health(self, worker_id: str):
        worker = await self.worker_registry.get_worker(worker_id)

        if worker is None:
            return False

        heartbeat = worker.get("last_heartbeat")

        if not heartbeat:
            return False

        if isinstance(heartbeat, str):
            heartbeat = datetime.fromisoformat(
                heartbeat.replace("Z", "+00:00")
            )

        elapsed = (
            datetime.now(timezone.utc) - heartbeat
        ).total_seconds()

        return elapsed <= self.heartbeat_timeout

    async def check_all_nodes(self):
        workers = await self.worker_registry.list_workers()

        for worker in workers:
            worker_id = worker["worker_id"]

            healthy = await self.check_node_health(worker_id)

            if not healthy:
                await self.worker_registry.update_worker(
                    worker_id,
                    {"status": "unavailable"},
                )

                logger.warning(
                    "Worker heartbeat timed out: %s",
                    worker_id,
                )

    async def start_monitoring(self, interval: int = 10):
        if self._running:
            return

        self._running = True

        async def monitor_loop():
            while self._running:
                try:
                    await self.check_all_nodes()
                except Exception:
                    logger.exception("Node health monitoring failed.")

                await asyncio.sleep(interval)

        self._monitor_task = asyncio.create_task(monitor_loop())

        logger.info("Node monitoring started.")

    async def stop_monitoring(self):
        self._running = False

        if self._monitor_task is not None:
            self._monitor_task.cancel()

            try:
                await self._monitor_task
            except asyncio.CancelledError:
                pass

            self._monitor_task = None

        logger.info("Node monitoring stopped.")