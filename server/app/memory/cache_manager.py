import threading
import time
from collections import OrderedDict
from typing import Any, Optional


class CacheManager:
    """
    General-purpose in-memory cache with LRU eviction and TTL support.

    Unlike KVCache, this cache stores arbitrary Python objects,
    such as request results, metadata, and reusable model information.
    """

    def __init__(
        self,
        max_size: int = 1000,
        default_ttl: Optional[float] = None,
    ):
        if max_size < 1:
            raise ValueError("max_size must be at least 1")

        self.max_size = max_size
        self.default_ttl = default_ttl

        self.cache = OrderedDict()
        self.lock = threading.RLock()

        self.hits = 0
        self.misses = 0
        self.evictions = 0

    def set(
        self,
        key: str,
        value: Any,
        ttl: Optional[float] = None,
    ):
        if not key:
            raise ValueError("Cache key cannot be empty")

        expiry = None
        effective_ttl = (
            self.default_ttl if ttl is None else ttl
        )

        if effective_ttl is not None:
            if effective_ttl <= 0:
                self.delete(key)
                return

            expiry = time.monotonic() + effective_ttl

        with self.lock:
            self._remove_expired()

            if key in self.cache:
                self.cache.pop(key)

            while len(self.cache) >= self.max_size:
                self.cache.popitem(last=False)
                self.evictions += 1

            self.cache[key] = {
                "value": value,
                "expires_at": expiry,
            }

    def get(self, key: str, default=None):
        with self.lock:
            entry = self.cache.get(key)

            if entry is None:
                self.misses += 1
                return default

            expiry = entry["expires_at"]

            if expiry is not None and time.monotonic() >= expiry:
                self.cache.pop(key, None)
                self.misses += 1
                return default

            self.cache.move_to_end(key)
            self.hits += 1

            return entry["value"]

    def delete(self, key: str):
        with self.lock:
            return self.cache.pop(key, None) is not None

    def exists(self, key: str):
        with self.lock:
            entry = self.cache.get(key)

            if entry is None:
                return False

            expiry = entry["expires_at"]

            if expiry is not None and time.monotonic() >= expiry:
                self.cache.pop(key, None)
                return False

            return True

    def clear(self):
        with self.lock:
            self.cache.clear()

    def _remove_expired(self):
        now = time.monotonic()

        expired_keys = [
            key
            for key, entry in self.cache.items()
            if (
                entry["expires_at"] is not None
                and now >= entry["expires_at"]
            )
        ]

        for key in expired_keys:
            self.cache.pop(key, None)

    def get_statistics(self):
        with self.lock:
            self._remove_expired()

            return {
                "cache_size": len(self.cache),
                "max_size": self.max_size,
                "hits": self.hits,
                "misses": self.misses,
                "evictions": self.evictions,
                "hit_rate": round(
                    self.hits / max(self.hits + self.misses, 1),
                    4,
                ),
            }