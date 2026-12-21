
"""
Distributed Worker Failure Detector
Distributed Memory Grid for Real-Time LLM Inference.

Responsibilities:
- Detect worker failures.
- Monitor heartbeat timestamps.
- Identify unavailable workers.
- Update cluster node states.
- Detect worker recovery.
"""

import asyncio
import logging
import time

from typing import Optional

from app.distributed.master.cluster_coordinator import (
    ClusterCoordinator,
    NodeState,
)

logger = logging.getLogger(__name__)


class FailureDetector:
    """
    Detects failed or unreachable worker nodes.

    A worker is considered unhealthy when its last
    heartbeat exceeds the configured timeout.
    """

    def __init__(
        self,
        coordinator: ClusterCoordinator,
        heartbeat_timeout: float = 30.0,
        check_interval: float = 5.0,
    ) -> None:

        if heartbeat_timeout <= 0 or check_interval <= 0:
            raise ValueError(
                "Timeout and check interval must be positive."
            )

        self.coordinator = coordinator
        self.heartbeat_timeout = heartbeat_timeout
        self.check_interval = check_interval

        self._running = False
        self._monitor_task: Optional[asyncio.Task] = None

        self._failed_nodes: set[str] = set()
        self._lock = asyncio.Lock()

    @property
    def failed_nodes(self) -> set[str]:
        return self._failed_nodes.copy()

    async def check_worker(
        self,
        node_id: str,
    ) -> bool:
        """
        Check whether a worker has exceeded its heartbeat timeout.

        Returns True when the worker is healthy.
        """

        node = await self.coordinator.get_worker(node_id)

        if node is None:
            return False

        if node.last_heartbeat is None:
            return False

        elapsed = time.time() - node.last_heartbeat

        healthy = elapsed <= self.heartbeat_timeout

        if not healthy:
            await self.mark_worker_failed(node_id)

        elif node.state == NodeState.UNHEALTHY:
            await self.mark_worker_recovered(node_id)

        return healthy

    async def mark_worker_failed(
        self,
        node_id: str,
    ) -> None:

        async with self._lock:

            if node_id in self._failed_nodes:
                return

            updated = await self.coordinator.update_node_state(
                node_id,
                NodeState.UNHEALTHY,
            )

            if updated:
                self._failed_nodes.add(node_id)

                logger.warning(
                    "Worker failure detected: %s",
                    node_id,
                )

    async def mark_worker_recovered(
        self,
        node_id: str,
    ) -> None:

        async with self._lock:

            updated = await self.coordinator.update_node_state(
                node_id,
                NodeState.ACTIVE,
            )

            if updated:
                self._failed_nodes.discard(node_id)

                logger.info(
                    "Worker recovered: %s",
                    node_id,
                )

    async def scan_workers(self) -> None:
        """
        Inspect all registered workers.
        """

        workers = list(
            self.coordinator.nodes.keys()
        )

        for node_id in workers:

            if not self._running:
                break

            try:
                await self.check_worker(node_id)

            except asyncio.CancelledError:
                raise

            except Exception:
                logger.exception(
                    "Failure detection error for worker %s",
                    node_id,
                )

    async def _monitor_loop(self) -> None:
        """
        Background failure detection loop.
        """

        logger.info(
            "Worker failure detection started."
        )

        while self._running:

            try:

                await self.scan_workers()

                await asyncio.sleep(
                    self.check_interval
                )

            except asyncio.CancelledError:
                raise

            except Exception:
                logger.exception(
                    "Failure detection loop encountered an error."
                )

                await asyncio.sleep(
                    self.check_interval
                )

    async def start(self) -> None:

        if self._running:
            return

        self._running = True

        self._monitor_task = asyncio.create_task(
            self._monitor_loop(),
            name="worker-failure-detector",
        )

        logger.info(
            "Failure detector started."
        )

    async def stop(self) -> None:

        self._running = False

        if self._monitor_task:

            self._monitor_task.cancel()

            await asyncio.gather(
                self._monitor_task,
                return_exceptions=True,
            )

            self._monitor_task = None

        logger.info(
            "Failure detector stopped."
        )
