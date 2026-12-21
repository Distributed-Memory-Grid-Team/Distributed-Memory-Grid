
"""
Distributed cache synchronization.

Coordinates cache updates and version information across
distributed workers.

Network replication is provided through an injected callback.
"""

import asyncio
import logging

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Awaitable, Callable


logger = logging.getLogger(__name__)


class CacheOperation(str, Enum):
    SET = "set"
    DELETE = "delete"
    INVALIDATE = "invalidate"


@dataclass
class CacheUpdate:
    """Represents a cache synchronization event."""

    key: str
    operation: CacheOperation
    source_node: str
    version: int

    value: Any = None
    timestamp: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        if not self.key:
            raise ValueError("Cache key cannot be empty")

        if not self.source_node:
            raise ValueError("Source node cannot be empty")

        if self.version < 1:
            raise ValueError("Version must be at least 1")

        if not isinstance(self.operation, CacheOperation):
            self.operation = CacheOperation(self.operation)


@dataclass
class SynchronizationStats:
    updates_sent: int = 0
    updates_received: int = 0
    updates_applied: int = 0
    updates_rejected: int = 0
    synchronization_errors: int = 0


ReplicationCallback = Callable[
    [CacheUpdate],
    Awaitable[Any] | Any,
]

ListenerCallback = Callable[
    [CacheUpdate],
    Awaitable[Any] | Any,
]


class CacheSynchronizer:
    """
    Coordinates cache synchronization across distributed nodes.

    The replication callback is responsible for transporting
    updates through gRPC or another communication layer.
    """

    def __init__(
        self,
        node_id: str,
        replication_callback: ReplicationCallback | None = None,
    ):
        if not node_id:
            raise ValueError("node_id cannot be empty")

        self.node_id = node_id
        self.replication_callback = replication_callback

        self._versions: dict[str, int] = {}
        self._listeners: list[ListenerCallback] = []

        self._lock = asyncio.Lock()
        self._running = False

        self.stats = SynchronizationStats()

    async def start(self) -> None:
        """Start the synchronizer."""

        if self._running:
            return

        self._running = True

        logger.info(
            "Cache synchronizer started on node %s",
            self.node_id,
        )

    async def stop(self) -> None:
        """Stop the synchronizer."""

        self._running = False

        logger.info(
            "Cache synchronizer stopped on node %s",
            self.node_id,
        )

    def register_listener(
        self,
        callback: ListenerCallback,
    ) -> None:
        """Register a callback for cache updates."""

        if callback not in self._listeners:
            self._listeners.append(callback)

    def unregister_listener(
        self,
        callback: ListenerCallback,
    ) -> None:
        """Remove a registered listener."""

        if callback in self._listeners:
            self._listeners.remove(callback)

    async def next_version(self, key: str) -> int:
        """Generate the next local version for a cache key."""

        if not key:
            raise ValueError("Cache key cannot be empty")

        async with self._lock:
            version = self._versions.get(key, 0) + 1
            self._versions[key] = version

            return version

    async def get_version(self, key: str) -> int:
        """Return the latest known version of a key."""

        async with self._lock:
            return self._versions.get(key, 0)

    async def publish_update(
        self,
        key: str,
        operation: CacheOperation,
        value: Any = None,
        metadata: dict[str, Any] | None = None,
    ) -> CacheUpdate:
        """
        Create and replicate a local cache update.

        Call this after the local cache operation succeeds.
        """

        if not self._running:
            raise RuntimeError("Cache synchronizer is not running")

        if not isinstance(operation, CacheOperation):
            operation = CacheOperation(operation)

        version = await self.next_version(key)

        update = CacheUpdate(
            key=key,
            operation=operation,
            source_node=self.node_id,
            version=version,
            value=value,
            metadata=metadata or {},
        )

        self.stats.updates_sent += 1

        await self._notify_listeners(update)

        if self.replication_callback is not None:
            try:
                result = self.replication_callback(update)

                if asyncio.iscoroutine(result):
                    await result

            except Exception:
                self.stats.synchronization_errors += 1

                logger.exception(
                    "Failed to replicate cache key %s",
                    key,
                )

                raise

        return update

    async def receive_update(
        self,
        update: CacheUpdate,
    ) -> bool:
        """
        Process an update received from another node.

        Returns False when the update is outdated.
        """

        if not self._running:
            raise RuntimeError("Cache synchronizer is not running")

        if not isinstance(update, CacheUpdate):
            raise TypeError("update must be a CacheUpdate")

        if update.source_node == self.node_id:
            return False

        self.stats.updates_received += 1

        async with self._lock:
            current_version = self._versions.get(
                update.key,
                0,
            )

            if update.version <= current_version:
                self.stats.updates_rejected += 1

                return False

            self._versions[update.key] = update.version

        await self._notify_listeners(update)

        self.stats.updates_applied += 1

        return True

    async def _notify_listeners(
        self,
        update: CacheUpdate,
    ) -> None:
        """Notify all registered cache listeners."""

        for callback in list(self._listeners):
            try:
                result = callback(update)

                if asyncio.iscoroutine(result):
                    await result

            except Exception:
                self.stats.synchronization_errors += 1

                logger.exception(
                    "Cache listener failed for key %s",
                    update.key,
                )

    def get_stats(self) -> dict[str, int]:
        """Return synchronization statistics."""

        return {
            "updates_sent": self.stats.updates_sent,
            "updates_received": self.stats.updates_received,
            "updates_applied": self.stats.updates_applied,
            "updates_rejected": self.stats.updates_rejected,
            "synchronization_errors": (
                self.stats.synchronization_errors
            ),
        }
