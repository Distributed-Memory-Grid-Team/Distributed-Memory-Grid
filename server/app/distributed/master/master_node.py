from app.core.config import settings
from app.core.logging import logger

from app.distributed.master.worker_registry import WorkerRegistry
from app.distributed.master.node_manager import NodeManager
from app.distributed.master.task_dispatcher import TaskDispatcher


class MasterNode:
    """
    Central coordinator of the Distributed Memory Grid.

    Responsible for:
    - Worker registration
    - Worker health monitoring
    - Task dispatching
    - Cluster status
    """

    def __init__(
        self,
        host: str | None = None,
        port: int | None = None,
        heartbeat_timeout: int | None = None,
    ):
        self.host = host or settings.MASTER_HOST
        self.port = port or settings.MASTER_PORT

        self.worker_registry = WorkerRegistry()

        self.node_manager = NodeManager(
            worker_registry=self.worker_registry,
            heartbeat_timeout=(
                heartbeat_timeout or settings.WORKER_TIMEOUT
            ),
        )

        self.task_dispatcher = TaskDispatcher(
            worker_registry=self.worker_registry
        )

        self.initialized = False

    async def start(self):
        if self.initialized:
            return

        await self.node_manager.start_monitoring()

        self.initialized = True

        logger.info(
            "Master node started at %s:%s",
            self.host,
            self.port,
        )

    async def stop(self):
        await self.node_manager.stop_monitoring()

        self.initialized = False

        logger.info("Master node stopped.")

    async def register_worker(self, worker):
        return await self.worker_registry.register_worker(worker)

    async def get_workers(self):
        return await self.worker_registry.list_workers()

    async def dispatch_task(
        self,
        task_type: str,
        payload: dict,
        preferred_worker: str | None = None,
    ):
        return await self.task_dispatcher.dispatch_task(
            task_type=task_type,
            payload=payload,
            preferred_worker=preferred_worker,
        )

    async def get_status(self):
        summary = await self.worker_registry.get_cluster_summary()

        return {
            "node_type": "master",
            "host": self.host,
            "port": self.port,
            "status": "active" if self.initialized else "stopped",
            "initialized": self.initialized,
            **summary,
        }