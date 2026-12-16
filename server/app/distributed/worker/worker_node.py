import uuid
from datetime import datetime, timezone

from app.core.config import settings
from app.core.logging import logger

from app.distributed.worker.worker_executor import WorkerExecutor
from app.distributed.worker.worker_manager import WorkerManager
from app.distributed.worker.worker_monitor import WorkerMonitor


class WorkerNode:
    """
    Represents an individual distributed compute worker.

    A worker can register with a master node, execute tasks,
    report resource usage and send heartbeat updates.
    """

    def __init__(
        self,
        worker_id: str | None = None,
        hostname: str = "localhost",
        master_node=None,
        device: str = "cpu",
        grpc_port: int | None = None,
    ):
        self.worker_id = worker_id or str(uuid.uuid4())

        self.hostname = hostname
        self.master_node = master_node
        self.device = device

        self.grpc_port = grpc_port or settings.WORKER_PORT

        self.executor = WorkerExecutor()
        self.manager = WorkerManager(self.executor)

        self.monitor = WorkerMonitor(
            worker_id=self.worker_id,
            worker_manager=self.manager,
            heartbeat_interval=settings.HEARTBEAT_INTERVAL,
        )

        self.status = "initializing"
        self.started_at = None

    def register_handler(self, task_type: str, handler):
        self.executor.register_handler(task_type, handler)

    async def start(self):
        if self.status == "active":
            return

        await self.manager.start()

        self.started_at = datetime.now(timezone.utc)

        if self.master_node is not None:
            import socket

            registration = {
                "worker_id": self.worker_id,
                "hostname": self.hostname,
                "ip_address": socket.gethostbyname(
                    self.hostname
                ) if self.hostname != "localhost" else "127.0.0.1",
                "grpc_port": self.grpc_port,
                "device": self.device,
                "status": "active",
                "total_memory_mb": 0.0,
                "available_memory_mb": 0.0,
                "supported_models": [],
            }

            await self.master_node.register_worker(registration)

        self.status = "active"

        await self.monitor.start(
            callback=self._send_heartbeat
        )

        logger.info("Worker node started: %s", self.worker_id)

    async def _send_heartbeat(self, heartbeat_data):
        if self.master_node is None:
            return

        await self.master_node.worker_registry.update_worker(
            self.worker_id,
            {
                "status": "active",
                **heartbeat_data["metrics"],
                "last_heartbeat": heartbeat_data["last_heartbeat"],
            },
        )

    async def execute_task(
        self,
        task_id: str,
        task_type: str,
        payload: dict,
    ):
        if self.status != "active":
            raise RuntimeError("Worker node is not active.")

        return await self.manager.execute_task(
            task_id=task_id,
            task_type=task_type,
            payload=payload,
        )

    def get_status(self):
        return {
            "worker_id": self.worker_id,
            "hostname": self.hostname,
            "device": self.device,
            "grpc_port": self.grpc_port,
            "status": self.status,
            "uptime_seconds": self.monitor.get_uptime(),
            "metrics": self.monitor.collect_metrics(),
            "executor": self.executor.get_statistics(),
        }

    async def stop(self):
        await self.monitor.stop()
        await self.manager.stop()

        if self.master_node is not None:
            await self.master_node.worker_registry.update_worker(
                self.worker_id,
                {"status": "disconnected"},
            )

        self.status = "disconnected"

        logger.info("Worker node stopped: %s", self.worker_id)