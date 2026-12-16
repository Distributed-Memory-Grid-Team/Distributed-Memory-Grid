from app.core.logging import logger
from app.services.worker_service import WorkerService
from app.schemas.metrics_schema import ClusterMetrics


class ClusterService:
    """Provides distributed cluster information and operations."""

    def __init__(self, master_node=None, worker_service=None):
        self.master_node = master_node
        self.worker_service = worker_service or WorkerService()

    def set_master_node(self, master_node):
        self.master_node = master_node

    def get_cluster_status(self) -> dict:
        workers = self.worker_service.list_workers()

        active = sum(
            1 for worker in workers
            if worker.status == "active"
        )

        busy = sum(
            1 for worker in workers
            if worker.status == "busy"
        )

        failed = sum(
            1 for worker in workers
            if worker.status in ("failed", "unavailable", "disconnected")
        )

        status = {
            "cluster_name": "Distributed Memory Grid",
            "master_status": (
                "active" if self.master_node is not None else "not_initialized"
            ),
            "total_workers": len(workers),
            "active_workers": active,
            "busy_workers": busy,
            "failed_workers": failed,
            "cluster_healthy": (
                self.master_node is not None
                and len(workers) > 0
                and failed == 0
            ),
            "workers": [
                worker.model_dump(mode="json")
                for worker in workers
            ],
        }

        logger.info(
            "Cluster status requested: %d workers",
            len(workers),
        )

        return status

    def get_cluster_metrics(self) -> ClusterMetrics:
        workers = self.worker_service.list_workers()

        active = sum(
            1 for worker in workers
            if worker.status == "active"
        )

        busy = sum(
            1 for worker in workers
            if worker.status == "busy"
        )

        failed = sum(
            1 for worker in workers
            if worker.status in ("failed", "unavailable", "disconnected")
        )

        total_memory = sum(
            worker.total_memory_mb for worker in workers
        )

        available_memory = sum(
            worker.available_memory_mb for worker in workers
        )

        cpu_values = [
            worker.cpu_usage_percent for worker in workers
        ]

        average_cpu = (
            sum(cpu_values) / len(cpu_values)
            if cpu_values else 0.0
        )

        return ClusterMetrics(
            total_workers=len(workers),
            active_workers=active,
            busy_workers=busy,
            failed_workers=failed,
            total_cpu_usage_percent=average_cpu,
            total_memory_mb=total_memory,
            available_memory_mb=available_memory,
            workers=[],
        )

    async def get_master_health(self) -> dict:
        if self.master_node is None:
            return {
                "status": "not_initialized",
                "message": "Master node has not been initialized.",
            }

        if hasattr(self.master_node, "get_status"):
            result = self.master_node.get_status()

            if hasattr(result, "__await__"):
                result = await result

            return result

        return {
            "status": "active",
            "message": "Master node is initialized.",
        }