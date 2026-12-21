
"""
Distributed Worker Heartbeat Manager
Distributed Memory Grid for Real-Time LLM Inference.

Responsibilities:
- Receive worker heartbeat messages.
- Maintain worker heartbeat timestamps.
- Track worker availability.
- Update cluster state.
- Provide heartbeat statistics.
"""

import asyncio
import logging
import time

from typing import Any, Optional

from app.distributed.master.cluster_coordinator import (
    ClusterCoordinator,
    NodeState,
)

logger = logging.getLogger(__name__)


class HeartbeatManager:
    """
    Central heartbeat manager for the Master Node.

    Workers periodically send heartbeat messages to
    the Master through the gRPC communication layer.
    """

    def __init__(
        self,
        coordinator: ClusterCoordinator,
        heartbeat_interval: float = 10.0,
        heartbeat_timeout: float = 30.0,
    ) -> None:

        if heartbeat_interval <= 0 or heartbeat_timeout <= 0:
            raise ValueError(
                "Heartbeat intervals must be positive."
            )

        if heartbeat_interval >= heartbeat_timeout:
            raise ValueError(
                "Heartbeat interval must be smaller than timeout."
            )

        self.coordinator = coordinator

        self.heartbeat_interval = heartbeat_interval
        self.heartbeat_timeout = heartbeat_timeout

        self._heartbeat_records: dict[str, dict[str, Any]] = {}

        self._lock = asyncio.Lock()
        self._running = False

        self._total_heartbeats = 0
        self._failed_heartbeats = 0

    async def receive_heartbeat(
        self,
        node_id: str,
        metadata: Optional[dict[str, Any]] = None,
    ) -> bool:
        """
        Receive a heartbeat from a registered worker.

        Unknown workers cannot register themselves through
        heartbeat messages.
        """

        if not node_id:
            return False

        async with self._lock:

            node = await self.coordinator.get_worker(
                node_id
            )

            if node is None:
                self._failed_heartbeats += 1

                logger.warning(
                    "Heartbeat received from unregistered worker: %s",
                    node_id,
                )

                return False

            current_time = time.time()

            updated = await self.coordinator.update_heartbeat(
                node_id,
                metadata,
            )

            if not updated:
                self._failed_heartbeats += 1
                return False

            record = self._heartbeat_records.get(node_id)

            if record is None:

                record = {
                    "node_id": node_id,
                    "first_seen": current_time,
                    "last_seen": current_time,
                    "total_received": 0,
                    "missed_heartbeats": 0,
                    "status": "healthy",
                    "metadata": {},
                }

                self._heartbeat_records[node_id] = record

            record["last_seen"] = current_time
            record["total_received"] += 1
            record["status"] = "healthy"

            if metadata:
                record["metadata"].update(metadata)

            self._total_heartbeats += 1

            logger.debug(
                "Heartbeat received from worker %s",
                node_id,
            )

            return True

    async def unregister_worker(
        self,
        node_id: str,
    ) -> bool:

        async with self._lock:

            record = self._heartbeat_records.pop(
                node_id,
                None,
            )

            logger.info(
                "Heartbeat tracking removed for worker %s",
                node_id,
            )

            return record is not None

    async def check_heartbeat(
        self,
        node_id: str,
    ) -> bool:
        """
        Check whether a worker heartbeat is recent.
        """

        async with self._lock:

            record = self._heartbeat_records.get(
                node_id
            )

            if record is None:
                return False

            elapsed = (
                time.time() - record["last_seen"]
            )

            healthy = elapsed <= self.heartbeat_timeout

            if not healthy:

                record["status"] = "stale"
                record["missed_heartbeats"] += 1

            return healthy

    async def get_heartbeat_status(
        self,
        node_id: str,
    ) -> Optional[dict[str, Any]]:

        async with self._lock:

            record = self._heartbeat_records.get(
                node_id
            )

            if record is None:
                return None

            elapsed = (
                time.time() - record["last_seen"]
            )

            return {
                **record,
                "last_seen": record["last_seen"],
                "seconds_since_last_heartbeat": round(
                    elapsed,
                    2,
                ),
                "healthy": (
                    elapsed <= self.heartbeat_timeout
                ),
            }

    async def get_all_heartbeats(self) -> list[dict[str, Any]]:
        """
        Retrieve heartbeat information for all workers.
        """

        async with self._lock:

            current_time = time.time()

            return [
                {
                    **record,
                    "seconds_since_last_heartbeat": round(
                        current_time - record["last_seen"],
                        2,
                    ),
                    "healthy": (
                        current_time - record["last_seen"]
                        <= self.heartbeat_timeout
                    ),
                }
                for record in self._heartbeat_records.values()
            ]

    async def get_statistics(self) -> dict[str, Any]:

        async with self._lock:

            current_time = time.time()

            healthy = sum(
                current_time - record["last_seen"]
                <= self.heartbeat_timeout
                for record in self._heartbeat_records.values()
            )

            return {
                "total_heartbeats": self._total_heartbeats,
                "failed_heartbeats": self._failed_heartbeats,
                "tracked_workers": len(
                    self._heartbeat_records
                ),
                "healthy_workers": healthy,
                "unhealthy_workers": (
                    len(self._heartbeat_records) - healthy
                ),
                "heartbeat_interval": self.heartbeat_interval,
                "heartbeat_timeout": self.heartbeat_timeout,
            }

    async def start(self) -> None:

        if self._running:
            return

        self._running = True

        logger.info(
            "Heartbeat manager started."
        )

    async def stop(self) -> None:

        self._running = False

        logger.info(
            "Heartbeat manager stopped."
        )
