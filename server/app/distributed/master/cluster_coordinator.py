
"""
Cluster Coordinator
Distributed Memory Grid for Real-Time LLM Inference.

Responsibilities:
- Manage distributed cluster membership.
- Coordinate worker registration and removal.
- Maintain cluster state.
- Track available workers.
- Coordinate node health.
- Provide cluster information to the Master Node.
"""

import asyncio
import logging
import time

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Optional

logger = logging.getLogger(__name__)


class ClusterState(str, Enum):
    INITIALIZING = "initializing"
    ACTIVE = "active"
    DEGRADED = "degraded"
    UNAVAILABLE = "unavailable"
    SHUTTING_DOWN = "shutting_down"


class NodeState(str, Enum):
    REGISTERED = "registered"
    ACTIVE = "active"
    UNHEALTHY = "unhealthy"
    DISCONNECTED = "disconnected"
    REMOVED = "removed"


@dataclass
class ClusterNode:
    node_id: str
    address: str
    state: NodeState = NodeState.REGISTERED
    registered_at: float = field(default_factory=time.time)
    last_heartbeat: Optional[float] = None
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def is_available(self) -> bool:
        return self.state == NodeState.ACTIVE


class ClusterCoordinator:
    """
    Coordinates cluster membership and node state.

    Worker registration and health checks are maintained
    independently from the gRPC transport layer.
    """

    def __init__(
        self,
        master_id: str = "master-node",
        failure_detector=None,
        heartbeat_manager=None,
    ) -> None:

        self.master_id = master_id
        self.failure_detector = failure_detector
        self.heartbeat_manager = heartbeat_manager

        self._nodes: dict[str, ClusterNode] = {}

        self._state = ClusterState.INITIALIZING
        self._lock = asyncio.Lock()
        self._started = False

    @property
    def state(self) -> ClusterState:
        return self._state

    @property
    def nodes(self) -> dict[str, ClusterNode]:
        return self._nodes.copy()

    async def register_worker(
        self,
        node_id: str,
        address: str,
        metadata: Optional[dict[str, Any]] = None,
    ) -> ClusterNode:

        if not node_id or not address:
            raise ValueError(
                "Worker ID and address are required."
            )

        async with self._lock:

            existing = self._nodes.get(node_id)

            if existing:
                if existing.address != address:
                    raise ValueError(
                        f"Worker {node_id} is already registered "
                        "at another address."
                    )

                existing.state = NodeState.ACTIVE
                existing.last_heartbeat = time.time()

                if metadata:
                    existing.metadata.update(metadata)

                return existing

            node = ClusterNode(
                node_id=node_id,
                address=address,
                state=NodeState.ACTIVE,
                last_heartbeat=time.time(),
                metadata=metadata or {},
            )

            self._nodes[node_id] = node

            logger.info(
                "Worker %s registered at %s",
                node_id,
                address,
            )

            self._update_cluster_state()

            return node

    async def update_heartbeat(
        self,
        node_id: str,
        metadata: Optional[dict[str, Any]] = None,
    ) -> bool:

        async with self._lock:

            node = self._nodes.get(node_id)

            if node is None:
                return False

            node.last_heartbeat = time.time()
            node.state = NodeState.ACTIVE

            if metadata:
                node.metadata.update(metadata)

            self._update_cluster_state()

            return True

    async def update_node_state(
        self,
        node_id: str,
        state: NodeState,
    ) -> bool:

        async with self._lock:

            node = self._nodes.get(node_id)

            if node is None:
                return False

            node.state = state

            self._update_cluster_state()

            logger.info(
                "Worker %s state changed to %s",
                node_id,
                state.value,
            )

            return True

    async def remove_worker(
        self,
        node_id: str,
    ) -> bool:

        async with self._lock:

            node = self._nodes.pop(node_id, None)

            if node is None:
                return False

            node.state = NodeState.REMOVED

            self._update_cluster_state()

            logger.info(
                "Worker %s removed from cluster",
                node_id,
            )

            return True

    async def get_worker(
        self,
        node_id: str,
    ) -> Optional[ClusterNode]:

        return self._nodes.get(node_id)

    async def get_active_workers(self) -> list[ClusterNode]:

        return [
            node
            for node in self._nodes.values()
            if node.state == NodeState.ACTIVE
        ]

    async def get_available_worker_count(self) -> int:

        return len(await self.get_active_workers())

    def _update_cluster_state(self) -> None:

        if not self._started:
            self._state = ClusterState.INITIALIZING
            return

        if not self._nodes:
            self._state = ClusterState.UNAVAILABLE
            return

        active = sum(
            node.state == NodeState.ACTIVE
            for node in self._nodes.values()
        )

        if active == len(self._nodes):
            self._state = ClusterState.ACTIVE

        elif active > 0:
            self._state = ClusterState.DEGRADED

        else:
            self._state = ClusterState.UNAVAILABLE

    async def get_cluster_status(self) -> dict[str, Any]:

        async with self._lock:

            active = sum(
                node.state == NodeState.ACTIVE
                for node in self._nodes.values()
            )

            return {
                "master_id": self.master_id,
                "cluster_state": self._state.value,
                "total_workers": len(self._nodes),
                "active_workers": active,
                "unavailable_workers": len(self._nodes) - active,
                "workers": [
                    {
                        "node_id": node.node_id,
                        "address": node.address,
                        "state": node.state.value,
                        "last_heartbeat": node.last_heartbeat,
                        "metadata": node.metadata,
                    }
                    for node in self._nodes.values()
                ],
            }

    async def start(self) -> None:

        self._started = True

        self._update_cluster_state()

        logger.info(
            "Cluster coordinator started: %s",
            self.master_id,
        )

    async def stop(self) -> None:

        self._state = ClusterState.SHUTTING_DOWN
        self._started = False

        logger.info(
            "Cluster coordinator stopped."
        )
