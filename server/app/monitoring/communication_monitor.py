
"""
Communication Monitor.

Tracks inter-node communication statistics, message throughput,
RPC latency, connection failures, and communication errors.
"""

import asyncio
import logging
import time

from collections import defaultdict, deque
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


logger = logging.getLogger(__name__)


@dataclass
class CommunicationMetrics:
    messages_sent: int = 0
    messages_received: int = 0

    successful_requests: int = 0
    failed_requests: int = 0

    connection_attempts: int = 0
    connection_failures: int = 0

    total_latency_ms: float = 0.0
    min_latency_ms: float = 0.0
    max_latency_ms: float = 0.0

    last_activity: datetime | None = None

    errors: int = 0


@dataclass
class NodeCommunicationMetrics:
    node_id: str

    messages_sent: int = 0
    messages_received: int = 0

    successful_requests: int = 0
    failed_requests: int = 0

    connection_failures: int = 0

    average_latency_ms: float = 0.0

    last_activity: datetime | None = None


class CommunicationMonitor:
    """
    Monitors communication between distributed nodes.

    Call the record methods from gRPC interceptors,
    connection managers, or RPC client/server handlers.
    """

    def __init__(
        self,
        latency_window_size: int = 1000,
    ):
        if latency_window_size < 1:
            raise ValueError(
                "latency_window_size must be positive"
            )

        self.latency_window_size = latency_window_size

        self._metrics = CommunicationMetrics()

        self._node_metrics: dict[
            str,
            NodeCommunicationMetrics
        ] = {}

        self._latencies: deque[float] = deque(
            maxlen=latency_window_size
        )

        self._node_latencies: dict[
            str,
            deque[float]
        ] = defaultdict(
            lambda: deque(maxlen=latency_window_size)
        )

        self._lock = asyncio.Lock()

    def _get_node(
        self,
        node_id: str,
    ) -> NodeCommunicationMetrics:
        """Get or create per-node communication metrics."""

        if node_id not in self._node_metrics:
            self._node_metrics[node_id] = (
                NodeCommunicationMetrics(node_id=node_id)
            )

        return self._node_metrics[node_id]

    async def record_message_sent(
        self,
        node_id: str,
    ) -> None:
        """Record a message sent to a remote node."""

        async with self._lock:
            self._metrics.messages_sent += 1

            node = self._get_node(node_id)
            node.messages_sent += 1

            self._update_activity(node)

    async def record_message_received(
        self,
        node_id: str,
    ) -> None:
        """Record a message received from a remote node."""

        async with self._lock:
            self._metrics.messages_received += 1

            node = self._get_node(node_id)
            node.messages_received += 1

            self._update_activity(node)

    async def record_request_success(
        self,
        node_id: str,
        latency_ms: float,
    ) -> None:
        """Record a successful RPC request."""

        self._validate_latency(latency_ms)

        async with self._lock:
            self._metrics.successful_requests += 1

            node = self._get_node(node_id)
            node.successful_requests += 1

            self._record_latency(node, latency_ms)

    async def record_request_failure(
        self,
        node_id: str,
        error: str | None = None,
    ) -> None:
        """Record a failed RPC request."""

        async with self._lock:
            self._metrics.failed_requests += 1
            self._metrics.errors += 1

            node = self._get_node(node_id)
            node.failed_requests += 1

            self._update_activity(node)

        logger.warning(
            "RPC request failed for node %s: %s",
            node_id,
            error or "Unknown error",
        )

    async def record_connection_attempt(
        self,
        node_id: str,
    ) -> None:
        """Record a connection attempt."""

        async with self._lock:
            self._metrics.connection_attempts += 1

            node = self._get_node(node_id)

            self._update_activity(node)

    async def record_connection_failure(
        self,
        node_id: str,
        error: str | None = None,
    ) -> None:
        """Record a connection failure."""

        async with self._lock:
            self._metrics.connection_failures += 1
            self._metrics.errors += 1

            node = self._get_node(node_id)
            node.connection_failures += 1

            self._update_activity(node)

        logger.warning(
            "Connection failure for node %s: %s",
            node_id,
            error or "Unknown error",
        )

    def _record_latency(
        self,
        node: NodeCommunicationMetrics,
        latency_ms: float,
    ) -> None:
        """Update latency measurements."""

        self._latencies.append(latency_ms)

        self._node_latencies[node.node_id].append(
            latency_ms
        )

        self._metrics.total_latency_ms += latency_ms

        if (
            self._metrics.min_latency_ms == 0
            or latency_ms < self._metrics.min_latency_ms
        ):
            self._metrics.min_latency_ms = latency_ms

        self._metrics.max_latency_ms = max(
            self._metrics.max_latency_ms,
            latency_ms,
        )

        node_latencies = self._node_latencies[node.node_id]

        node.average_latency_ms = (
            sum(node_latencies) / len(node_latencies)
        )

        self._update_activity(node)

    @staticmethod
    def _validate_latency(latency_ms: float) -> None:
        if latency_ms < 0:
            raise ValueError(
                "Latency cannot be negative"
            )

    @staticmethod
    def _update_activity(
        node: NodeCommunicationMetrics,
    ) -> None:
        now = datetime.now(timezone.utc)

        node.last_activity = now

    async def record_error(
        self,
        node_id: str,
        error: str,
    ) -> None:
        """Record a general communication error."""

        async with self._lock:
            self._metrics.errors += 1

            node = self._get_node(node_id)
            self._update_activity(node)

        logger.error(
            "Communication error on node %s: %s",
            node_id,
            error,
        )

    async def get_average_latency(self) -> float:
        """Return average latency in the current window."""

        async with self._lock:
            if not self._latencies:
                return 0.0

            return (
                sum(self._latencies) / len(self._latencies)
            )

    async def get_latency_percentile(
        self,
        percentile: float = 95,
    ) -> float:
        """Calculate a latency percentile."""

        if not 0 <= percentile <= 100:
            raise ValueError(
                "percentile must be between 0 and 100"
            )

        async with self._lock:
            if not self._latencies:
                return 0.0

            values = sorted(self._latencies)

            index = int(
                (percentile / 100) * (len(values) - 1)
            )

            return values[index]

    async def get_node_metrics(
        self,
        node_id: str,
    ) -> dict[str, Any] | None:
        """Return communication metrics for one node."""

        async with self._lock:
            node = self._node_metrics.get(node_id)

            if node is None:
                return None

            return {
                "node_id": node.node_id,
                "messages_sent": node.messages_sent,
                "messages_received": node.messages_received,
                "successful_requests": node.successful_requests,
                "failed_requests": node.failed_requests,
                "connection_failures": node.connection_failures,
                "average_latency_ms": node.average_latency_ms,
                "last_activity": (
                    node.last_activity.isoformat()
                    if node.last_activity else None
                ),
            }

    async def get_all_node_metrics(self) -> list[dict[str, Any]]:
        """Return communication metrics for every node."""

        async with self._lock:
            node_ids = list(self._node_metrics.keys())

        results = []

        for node_id in node_ids:
            metrics = await self.get_node_metrics(node_id)

            if metrics is not None:
                results.append(metrics)

        return results

    async def get_metrics(self) -> dict[str, Any]:
        """Return aggregate communication metrics."""

        async with self._lock:
            metrics = self._metrics

            total_requests = (
                metrics.successful_requests
                + metrics.failed_requests
            )

            success_rate = (
                metrics.successful_requests / total_requests * 100
                if total_requests else 0.0
            )

            average_latency = (
                sum(self._latencies) / len(self._latencies)
                if self._latencies else 0.0
            )

            return {
                "messages_sent": metrics.messages_sent,
                "messages_received": metrics.messages_received,
                "successful_requests": metrics.successful_requests,
                "failed_requests": metrics.failed_requests,
                "connection_attempts": metrics.connection_attempts,
                "connection_failures": metrics.connection_failures,
                "success_rate_percent": round(success_rate, 2),
                "average_latency_ms": round(average_latency, 3),
                "min_latency_ms": metrics.min_latency_ms,
                "max_latency_ms": metrics.max_latency_ms,
                "p95_latency_ms": await self._percentile_unlocked(95),
                "errors": metrics.errors,
                "last_activity": (
                    metrics.last_activity.isoformat()
                    if metrics.last_activity else None
                ),
            }

    async def _percentile_unlocked(
        self,
        percentile: float,
    ) -> float:
        """Calculate percentile while caller holds the lock."""

        if not self._latencies:
            return 0.0

        values = sorted(self._latencies)

        index = int(
            (percentile / 100) * (len(values) - 1)
        )

        return values[index]

    async def reset_metrics(self) -> None:
        """Reset all communication statistics."""

        async with self._lock:
            self._metrics = CommunicationMetrics()

            self._node_metrics.clear()
            self._latencies.clear()
            self._node_latencies.clear()

    async def get_health_status(self) -> dict[str, Any]:
        """Return a communication health summary."""

        metrics = await self.get_metrics()

        failures = metrics["failed_requests"]
        connections = metrics["connection_failures"]

        if (
            metrics["connection_attempts"] > 0
            and connections >= metrics["connection_attempts"]
        ):
            status = "unhealthy"
        elif failures > metrics["successful_requests"]:
            status = "degraded"
        else:
            status = "healthy"

        return {
            "status": status,
            "metrics": metrics,
            "nodes": await self.get_all_node_metrics(),
        }
