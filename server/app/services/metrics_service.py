import time

from app.core.logging import logger
from app.schemas.metrics_schema import (
    SystemMetrics,
    WorkerMetrics,
    ClusterMetrics,
)


class MetricsService:
    """Collects system, worker and cluster performance metrics."""

    def __init__(self, worker_service=None, cluster_service=None):
        self.worker_service = worker_service
        self.cluster_service = cluster_service
        self.start_time = time.time()

        self.completed_requests = 0
        self.failed_requests = 0
        self.active_requests = 0

    def set_dependencies(self, worker_service=None, cluster_service=None):
        if worker_service is not None:
            self.worker_service = worker_service

        if cluster_service is not None:
            self.cluster_service = cluster_service

    def record_request_started(self):
        self.active_requests += 1

    def record_request_completed(self):
        self.active_requests = max(0, self.active_requests - 1)
        self.completed_requests += 1

    def record_request_failed(self):
        self.active_requests = max(0, self.active_requests - 1)
        self.failed_requests += 1

    def get_system_metrics(self) -> SystemMetrics:
        """Collect local machine resource usage."""

        try:
            import psutil

            cpu_usage = psutil.cpu_percent(interval=None)
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage("/")

            total_memory = memory.total / (1024 * 1024)
            available_memory = memory.available / (1024 * 1024)

            memory_usage = memory.percent
            disk_usage = disk.percent

        except ImportError:
            logger.warning(
                "psutil is not installed; system metrics are unavailable."
            )

            cpu_usage = 0.0
            memory_usage = 0.0
            total_memory = 0.0
            available_memory = 0.0
            disk_usage = 0.0

        except Exception:
            logger.exception("Failed to collect system metrics.")

            cpu_usage = 0.0
            memory_usage = 0.0
            total_memory = 0.0
            available_memory = 0.0
            disk_usage = 0.0

        return SystemMetrics(
            cpu_usage_percent=cpu_usage,
            memory_usage_percent=memory_usage,
            total_memory_mb=round(total_memory, 2),
            available_memory_mb=round(available_memory, 2),
            disk_usage_percent=disk_usage,
            active_requests=self.active_requests,
            completed_requests=self.completed_requests,
            failed_requests=self.failed_requests,
            uptime_seconds=round(time.time() - self.start_time, 2),
        )

    def get_worker_metrics(self) -> list[WorkerMetrics]:
        """Return resource metrics for registered workers."""

        if self.worker_service is None:
            return []

        workers = self.worker_service.list_workers()
        results = []

        for worker in workers:
            results.append(
                WorkerMetrics(
                    worker_id=worker.worker_id,
                    cpu_usage_percent=worker.cpu_usage_percent,
                    memory_usage_percent=worker.memory_usage_percent,
                    total_memory_mb=worker.total_memory_mb,
                    available_memory_mb=worker.available_memory_mb,
                )
            )

        return results

    def get_cluster_metrics(self) -> ClusterMetrics:
        """Return aggregated cluster metrics."""

        if self.cluster_service is not None:
            metrics = self.cluster_service.get_cluster_metrics()

            metrics.workers = self.get_worker_metrics()

            return metrics

        workers = self.get_worker_metrics()

        return ClusterMetrics(
            total_workers=len(workers),
            active_workers=0,
            busy_workers=0,
            failed_workers=0,
            workers=workers,
        )

    def get_all_metrics(self) -> dict:
        """Return system, worker and cluster metrics."""

        system = self.get_system_metrics()
        cluster = self.get_cluster_metrics()

        return {
            "system": system.model_dump(mode="json"),
            "cluster": cluster.model_dump(mode="json"),
            "workers": [
                worker.model_dump(mode="json")
                for worker in self.get_worker_metrics()
            ],
        }