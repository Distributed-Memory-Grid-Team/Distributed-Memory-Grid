
"""
Distributed Key-Value Cache.

Provides distributed cache placement, storage, retrieval,
deletion and worker ownership management.

Remote communication is injected through callbacks.
"""

import asyncio
import hashlib
import logging

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Awaitable, Callable


logger = logging.getLogger(__name__)


RemoteSetCallback = Callable[
    [str, str, Any],
    Awaitable[Any] | Any,
]

RemoteGetCallback = Callable[
    [str, str],
    Awaitable[Any] | Any,
]

RemoteDeleteCallback = Callable[
    [str, str],
    Awaitable[Any] | Any,
]


@dataclass
class KVCacheEntry:
    """Represents a distributed KV cache entry."""

    key: str
    value: Any

    owner_node: str

    version: int = 1

    created_at: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    updated_at: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class KVCacheStats:
    cache_hits: int = 0
    cache_misses: int = 0
    writes: int = 0
    reads: int = 0
    deletes: int = 0
    remote_reads: int = 0
    remote_writes: int = 0
    errors: int = 0


class DistributedKVCache:
    """
    Distributed KV cache manager.

    Workers are selected using consistent hashing.

    Local storage is maintained in memory. Remote storage
    requires the corresponding transport callbacks.
    """

    def __init__(
        self,
        node_id: str,
        virtual_nodes: int = 100,
        replication_factor: int = 1,
        remote_set: RemoteSetCallback | None = None,
        remote_get: RemoteGetCallback | None = None,
        remote_delete: RemoteDeleteCallback | None = None,
    ):
        if not node_id:
            raise ValueError("node_id cannot be empty")

        if virtual_nodes < 1:
            raise ValueError("virtual_nodes must be positive")

        if replication_factor < 1:
            raise ValueError(
                "replication_factor must be positive"
            )

        self.node_id = node_id
        self.virtual_nodes = virtual_nodes
        self.replication_factor = replication_factor

        self.remote_set = remote_set
        self.remote_get = remote_get
        self.remote_delete = remote_delete

        self._workers: set[str] = {node_id}

        self._ring: list[tuple[int, str]] = []

        self._cache: dict[str, KVCacheEntry] = {}

        self._lock = asyncio.Lock()
        self._running = False

        self.stats = KVCacheStats()

        self._rebuild_ring()

    async def start(self) -> None:
        """Start the distributed cache."""

        if self._running:
            return

        self._running = True

        logger.info(
            "Distributed KV cache started on %s",
            self.node_id,
        )

    async def stop(self) -> None:
        """Stop the distributed cache."""

        self._running = False

        logger.info(
            "Distributed KV cache stopped on %s",
            self.node_id,
        )

    def register_worker(self, worker_id: str) -> None:
        """Add a worker to the cache distribution ring."""

        if not worker_id:
            raise ValueError("worker_id cannot be empty")

        self._workers.add(worker_id)
        self._rebuild_ring()

    def unregister_worker(self, worker_id: str) -> None:
        """Remove a worker from the distribution ring."""

        if worker_id == self.node_id:
            raise ValueError("Cannot unregister the local node")

        self._workers.discard(worker_id)
        self._rebuild_ring()

    def _hash(self, value: str) -> int:
        """Generate a stable hash for a key or worker."""

        digest = hashlib.sha256(
            value.encode("utf-8")
        ).digest()

        return int.from_bytes(
            digest[:8],
            byteorder="big",
        )

    def _rebuild_ring(self) -> None:
        """Build the consistent hashing ring."""

        ring = []

        for worker_id in self._workers:
            for index in range(self.virtual_nodes):
                virtual_key = f"{worker_id}:{index}"

                ring.append(
                    (self._hash(virtual_key), worker_id)
                )

        self._ring = sorted(ring, key=lambda item: item[0])

    def get_owners(self, key: str) -> list[str]:
        """
        Return the primary owner and replica owners for a key.

        The result contains at most one entry per worker.
        """

        if not key:
            raise ValueError("Cache key cannot be empty")

        if not self._ring:
            return []

        key_hash = self._hash(key)

        start = 0

        for index, (position, _) in enumerate(self._ring):
            if position >= key_hash:
                start = index
                break
        else:
            start = 0

        owners = []

        for offset in range(len(self._ring)):
            index = (start + offset) % len(self._ring)

            worker_id = self._ring[index][1]

            if worker_id not in owners:
                owners.append(worker_id)

            if len(owners) >= min(
                self.replication_factor,
                len(self._workers),
            ):
                break

        return owners

    async def set(
        self,
        key: str,
        value: Any,
        metadata: dict[str, Any] | None = None,
    ) -> KVCacheEntry:
        """Store a key-value entry on its selected owner."""

        self._ensure_running()

        if not key:
            raise ValueError("Cache key cannot be empty")

        owners = self.get_owners(key)

        if not owners:
            raise RuntimeError("No cache workers are available")

        primary_owner = owners[0]

        async with self._lock:
            existing = self._cache.get(key)

            version = (
                existing.version + 1
                if existing is not None
                else 1
            )

            entry = KVCacheEntry(
                key=key,
                value=value,
                owner_node=primary_owner,
                version=version,
                metadata=metadata or {},
            )

            if primary_owner == self.node_id:
                self._cache[key] = entry

        try:
            if primary_owner != self.node_id:
                if self.remote_set is None:
                    raise RuntimeError(
                        "Remote set callback is not configured"
                    )

                result = self.remote_set(
                    primary_owner,
                    key,
                    entry,
                )

                if asyncio.iscoroutine(result):
                    await result

                self.stats.remote_writes += 1

            # Replicate to additional owners when configured.
            for replica in owners[1:]:
                if self.remote_set is None:
                    raise RuntimeError(
                        "Remote set callback is required for replication"
                    )

                result = self.remote_set(
                    replica,
                    key,
                    entry,
                )

                if asyncio.iscoroutine(result):
                    await result

                self.stats.remote_writes += 1

            self.stats.writes += 1

            return entry

        except Exception:
            self.stats.errors += 1

            # Avoid returning success for a partially replicated write.
            logger.exception(
                "Distributed cache write failed for key %s",
                key,
            )

            raise

    async def get(self, key: str) -> Any | None:
        """Retrieve a cache value from its primary owner."""

        self._ensure_running()

        if not key:
            raise ValueError("Cache key cannot be empty")

        self.stats.reads += 1

        owners = self.get_owners(key)

        if not owners:
            self.stats.cache_misses += 1
            return None

        primary_owner = owners[0]

        if primary_owner == self.node_id:
            async with self._lock:
                entry = self._cache.get(key)

            if entry is not None:
                self.stats.cache_hits += 1
                return entry.value

        elif self.remote_get is not None:
            try:
                result = self.remote_get(
                    primary_owner,
                    key,
                )

                if asyncio.iscoroutine(result):
                    result = await result

                if result is not None:
                    self.stats.cache_hits += 1
                    self.stats.remote_reads += 1

                    return (
                        result.value
                        if isinstance(result, KVCacheEntry)
                        else result
                    )

            except Exception:
                self.stats.errors += 1

                logger.exception(
                    "Remote cache read failed for key %s",
                    key,
                )

        # Try replicas if the primary does not return a value.
        for replica in owners[1:]:
            if replica == self.node_id:
                async with self._lock:
                    entry = self._cache.get(key)

                if entry is not None:
                    self.stats.cache_hits += 1
                    return entry.value

            elif self.remote_get is not None:
                try:
                    result = self.remote_get(replica, key)

                    if asyncio.iscoroutine(result):
                        result = await result

                    if result is not None:
                        self.stats.cache_hits += 1
                        self.stats.remote_reads += 1

                        return (
                            result.value
                            if isinstance(result, KVCacheEntry)
                            else result
                        )

                except Exception:
                    self.stats.errors += 1

                    logger.warning(
                        "Replica cache read failed on %s",
                        replica,
                        exc_info=True,
                    )

        self.stats.cache_misses += 1

        return None

    async def delete(self, key: str) -> bool:
        """Delete a cache entry from its owners."""

        self._ensure_running()

        owners = self.get_owners(key)

        deleted = False

        async with self._lock:
            if key in self._cache:
                del self._cache[key]
                deleted = True

        for owner in owners:
            if owner == self.node_id:
                continue

            if self.remote_delete is None:
                continue

            try:
                result = self.remote_delete(owner, key)

                if asyncio.iscoroutine(result):
                    result = await result

                deleted = bool(result) or deleted

            except Exception:
                self.stats.errors += 1

                logger.exception(
                    "Remote cache deletion failed for key %s",
                    key,
                )

        if deleted:
            self.stats.deletes += 1

        return deleted

    async def invalidate_all(self) -> int:
        """Remove all locally stored entries."""

        self._ensure_running()

        async with self._lock:
            count = len(self._cache)

            self._cache.clear()

        return count

    async def get_local_entry(
        self,
        key: str,
    ) -> KVCacheEntry | None:
        """Return the complete locally stored entry."""

        async with self._lock:
            return self._cache.get(key)

    async def get_local_keys(self) -> list[str]:
        """Return locally stored cache keys."""

        async with self._lock:
            return list(self._cache.keys())

    def get_stats(self) -> dict[str, Any]:
        """Return cache statistics."""

        return {
            "node_id": self.node_id,
            "worker_count": len(self._workers),
            "local_entries": len(self._cache),
            "replication_factor": self.replication_factor,
            "cache_hits": self.stats.cache_hits,
            "cache_misses": self.stats.cache_misses,
            "writes": self.stats.writes,
            "reads": self.stats.reads,
            "deletes": self.stats.deletes,
            "remote_reads": self.stats.remote_reads,
            "remote_writes": self.stats.remote_writes,
            "errors": self.stats.errors,
        }

    def _ensure_running(self) -> None:
        if not self._running:
            raise RuntimeError(
                "Distributed KV cache is not running"
            )
