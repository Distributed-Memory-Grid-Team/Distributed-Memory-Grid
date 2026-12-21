
"""
Cluster Monitor.

Monitors distributed cluster health, worker availability,
resource utilization, and node status.
"""

import asyncio
import logging

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable


logger = logging.getLogger(__name__)


@dataclass
class NodeMetrics:
    node_id: str
    status: str = "unknown"

    cpu_usage: float = 0.0
    memory_usage: float = 0.0
    gpu_usage: float = 0.0

    active_tasks: int = 0
    completed_tasks: int = 0
    failed_tasks: int = 0

    last_heartbeat: datetime | None = None
    last_updated: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class ClusterMetrics:
    total_nodes: int = 0
    active_nodes: int = 0
    unhealthy_nodes: int = 0
    disconnected_nodes: int = 0

    total_active_tasks: int = 0
    total_completed_tasks: int = 0
    total_failed_tasks: int = 0

    average_cpu_usage: float = 0.0
    average_memory_usage: float = 0.0
    average_gpu_usage: float = 0.0

    cluster_status: str = "initializing"

    last_updated: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )


class ClusterMonitor:
    """
    Tracks cluster-wide health and performance.

    Metrics can be updated by worker heartbeat handlers,
    resource monitors, or a cluster metrics provider.
    """

    def __init__(
        self,
        collection_interval: float = 5.0,
        heartbeat_timeout: float = 30.0,
        metrics_provider: Callable | None = None,
    ):
        if collection_interval <= 0:
            raise ValueError(
                "collection_interval must be positive"
            )

        if heartbeat_timeout <= 0:
            raise ValueError(
                "heartbeat_timeout must be positive"
            )

        self.collection_interval = collection_interval
        self.heartbeat_timeout = heartbeat_timeout
        self.metrics_provider = metrics_provider

        self._nodes: dict[str, NodeMetrics] = {}

        self._cluster_metrics = ClusterMetrics()

        self._lock = asyncio.Lock()
        self._running = False
        self._monitor_task: asyncio.Task | None = None

    async def start(self) -> None:
        """Start periodic cluster monitoring."""

        if self._running:
            return

        self._running = True

        self._monitor_task = asyncio.create_task(
            self._monitor_loop(),
            name="cluster-monitor",
        )

        logger.info("Cluster monitor started")

    async def stop(self) -> None:
        """Stop periodic monitoring."""

        self._running = False

        if self._monitor_task:
            self._monitor_task.cancel()

            try:
                await self._monitor_task
            except asyncio.CancelledError:
                pass

            self._monitor_task = None

        logger.info("Cluster monitor stopped")

    async def register_node(
        self,
        node_id: str,
        metadata: dict[str, Any] | None = None,
    ) -> NodeMetrics:
        """Register a node for monitoring."""

        if not node_id:
            raise ValueError("node_id cannot be empty")

        async with self._lock:
            node = self._nodes.get(node_id)

            if node is None:
                node = NodeMetrics(
                    node_id=node_id,
                    status="registered",
                    metadata=metadata or {},
                )

                self._nodes[node_id] = node
            else:
                node.metadata.update(metadata or {})
                node.status = "registered"
                node.last_updated = datetime.now(timezone.utc)

            return node

    async def remove_node(self, node_id: str) -> bool:
        """Remove a node from monitoring."""

        async with self._lock:
            return self._nodes.pop(node_id, None) is not None

    async def update_node_metrics(
        self,
        node_id: str,
        cpu_usage: float | None = None,
        memory_usage: float | None = None,
        gpu_usage: float | None = None,
        active_tasks: int | None = None,
        completed_tasks: int | None = None,
        failed_tasks: int | None = None,
        status: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> NodeMetrics:
        """Update metrics for a particular node."""

        async with self._lock:
            node = self._nodes.get(node_id)

            if node is None:
                node = NodeMetrics(node_id=node_id)
                self._nodes[node_id] = node

            for name, value in (
                ("cpu_usage", cpu_usage),
                ("memory_usage", memory_usage),
                ("gpu_usage", gpu_usage),
            ):
                if value is not None:
                    if not 0 <= value <= 100:
                        raise ValueError(
                            f"{name} must be between 0 and 100"
                        )

                    setattr(node, name, float(value))

            for name, value in (
                ("active_tasks", active_tasks),
                ("completed_tasks", completed_tasks),
                ("failed_tasks", failed_tasks),
            ):
                if value is not None:
                    if value < 0:
                        raise ValueError(
                            f"{name} cannot be negative"
                        )

                    setattr(node, name, int(value))

            if status is not None:
                node.status = status

            if metadata:
                node.metadata.update(metadata)

            node.last_updated = datetime.now(timezone.utc)

            return node

    async def record_heartbeat(
        self,
        node_id: str,
    ) -> None:
        """Record a worker heartbeat."""

        now = datetime.now(timezone.utc)

        async with self._lock:
            node = self._nodes.get(node_id)

            if node is None:
                node = NodeMetrics(node_id=node_id)
                self._nodes[node_id] = node

            node.last_heartbeat = now
            node.last_updated = now

            if node.status in ("registered", "unhealthy", "disconnected"):
                node.status = "active"

    async def _check_node_health(self) -> None:
        """Mark nodes unhealthy when their heartbeat expires."""

        now = datetime.now(timezone.utc)

        async with self._lock:
            for node in self._nodes.values():
                if node.status in ("disconnected", "failed"):
                    continue

                if node.last_heartbeat is None:
                    continue

                elapsed = (
                    now - node.last_heartbeat
                ).total_seconds()

                if elapsed > self.heartbeat_timeout:
                    node.status = "unhealthy"

    async def _collect_provider_metrics(self) -> None:
        """Collect metrics from an optional external provider."""

        if self.metrics_provider is None:
            return

        try:
            result = self.metrics_provider()

            if asyncio.iscoroutine(result):
                result = await result

            if not isinstance(result, dict):
                return

            for node_id, metrics in result.items():
                if not isinstance(metrics, dict):
                    continue

                await self.update_node_metrics(
                    node_id=node_id,
                    **{
                        key: value
                        for key, value in metrics.items()
                        if key in {
                            "cpu_usage",
                            "memory_usage",
                            "gpu_usage",
                            "active_tasks",
                            "completed_tasks",
                            "failed_tasks",
                            "status",
                            "metadata",
                        }
                    },
                )

        except Exception:
            logger.exception(
                "Failed to collect cluster metrics"
            )

    async def collect_metrics(self) -> ClusterMetrics:
        """Calculate cluster-wide metrics."""

        await self._collect_provider_metrics()
        await self._check_node_health()

        async with self._lock:
            nodes = list(self._nodes.values())

            total = len(nodes)

            active = sum(
                node.status == "active"
                for node in nodes
            )

            unhealthy = sum(
                node.status == "unhealthy"
                for node in nodes
            )

            disconnected = sum(
                node.status == "disconnected"
                for node in nodes
            )

            cpu_values = [
                node.cpu_usage for node in nodes
                if node.status == "active"
            ]

            memory_values = [
                node.memory_usage for node in nodes
                if node.status == "active"
            ]

            gpu_values = [
                node.gpu_usage for node in nodes
                if node.status == "active"
            ]

            self._cluster_metrics = ClusterMetrics(
                total_nodes=total,
                active_nodes=active,
                unhealthy_nodes=unhealthy,
                disconnected_nodes=disconnected,

                total_active_tasks=sum(
                    node.active_tasks for node in nodes
                ),

                total_completed_tasks=sum(
                    node.completed_tasks for node in nodes
                ),

                total_failed_tasks=sum(
                    node.failed_tasks for node in nodes
                ),

                average_cpu_usage=(
                    sum(cpu_values) / len(cpu_values)
                    if cpu_values else 0.0
                ),

                average_memory_usage=(
                    sum(memory_values) / len(memory_values)
                    if memory_values else 0.0
                ),

                average_gpu_usage=(
                    sum(gpu_values) / len(gpu_values)
                    if gpu_values else 0.0
                ),

                cluster_status=self._determine_cluster_status(
                    total,
                    active,
                    unhealthy,
                    disconnected,
                ),
            )

            return self._cluster_metrics

    @staticmethod
    def _determine_cluster_status(
        total: int,
        active: int,
        unhealthy: int,
        disconnected: int,
    ) -> str:
        if total == 0:
            return "initializing"

        if active == total:
            return "healthy"

        if active == 0:
            return "unavailable"

        if unhealthy > 0 or disconnected > 0:
            return "degraded"

        return "degraded"

    async def _monitor_loop(self) -> None:
        """Run periodic monitoring."""

        while self._running:
            try:
                await self.collect_metrics()

            except asyncio.CancelledError:
                raise

            except Exception:
                logger.exception(
                    "Cluster monitoring cycle failed"
                )

            await asyncio.sleep(self.collection_interval)

    async def get_node_metrics(
        self,
        node_id: str,
    ) -> dict[str, Any] | None:
        """Get metrics for one node."""

        async with self._lock:
            node = self._nodes.get(node_id)

            if node is None:
                return None

            return {
                "node_id": node.node_id,
                "status": node.status,
                "cpu_usage": node.cpu_usage,
                "memory_usage": node.memory_usage,
                "gpu_usage": node.gpu_usage,
                "active_tasks": node.active_tasks,
                "completed_tasks": node.completed_tasks,
                "failed_tasks": node.failed_tasks,
                "last_heartbeat": (
                    node.last_heartbeat.isoformat()
                    if node.last_heartbeat else None
                ),
                "last_updated": node.last_updated.isoformat(),
                "metadata": dict(node.metadata),
            }

    async def get_all_node_metrics(self) -> list[dict[str, Any]]:
        """Get metrics for all registered nodes."""

        async with self._lock:
            node_ids = list(self._nodes.keys())

        results = []

        for node_id in node_ids:
            metrics = await self.get_node_metrics(node_id)

            if metrics is not None:
                results.append(metrics)

        return results

    async def get_cluster_metrics(self) -> dict[str, Any]:
        """Return the latest cluster metrics."""

        async with self._lock:
            metrics = self._cluster_metrics

            return {
                "total_nodes": metrics.total_nodes,
                "active_nodes": metrics.active_nodes,
                "unhealthy_nodes": metrics.unhealthy_nodes,
                "disconnected_nodes": metrics.disconnected_nodes,
                "total_active_tasks": metrics.total_active_tasks,
                "total_completed_tasks": metrics.total_completed_tasks,
                "total_failed_tasks": metrics.total_failed_tasks,
                "average_cpu_usage": metrics.average_cpu_usage,
                "average_memory_usage": metrics.average_memory_usage,
                "average_gpu_usage": metrics.average_gpu_usage,
                "cluster_status": metrics.cluster_status,
                "last_updated": metrics.last_updated.isoformat(),
            }

    async def get_health_status(self) -> dict[str, Any]:
        """Return a fresh cluster health report."""

        await self.collect_metrics()

        return {
            "cluster": await self.get_cluster_metrics(),
            "nodes": await self.get_all_node_metrics(),
        }
