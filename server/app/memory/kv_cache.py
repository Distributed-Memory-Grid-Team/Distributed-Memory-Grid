import threading
import time
from typing import Any, Dict, Optional


class KVCache:
    """
    Stores key and value tensors for transformer attention.

    Cache entries are indexed by request ID and layer ID.
    This implementation supports storing tensors from different
    devices, but does not itself implement model-specific cache
    layout or distributed KV transfer.
    """

    def __init__(self, max_entries: int = 1000):
        if max_entries < 1:
            raise ValueError("max_entries must be at least 1")

        self.max_entries = max_entries
        self.cache: Dict[str, Dict[int, dict]] = {}
        self.access_times: Dict[str, float] = {}
        self.lock = threading.RLock()

        self.total_insertions = 0
        self.total_hits = 0
        self.total_misses = 0
        self.evictions = 0

    def put(
        self,
        request_id: str,
        layer_id: int,
        key: Any,
        value: Any,
    ):
        with self.lock:
            if request_id not in self.cache:
                self._evict_if_needed()
                self.cache[request_id] = {}

            self.cache[request_id][layer_id] = {
                "key": key,
                "value": value,
            }

            self.access_times[request_id] = time.time()
            self.total_insertions += 1

    def get(self, request_id: str, layer_id: int) -> Optional[dict]:
        with self.lock:
            layers = self.cache.get(request_id)

            if layers is None or layer_id not in layers:
                self.total_misses += 1
                return None

            self.access_times[request_id] = time.time()
            self.total_hits += 1

            return layers[layer_id]

    def get_all(self, request_id: str):
        with self.lock:
            layers = self.cache.get(request_id)

            if layers is None:
                self.total_misses += 1
                return None

            self.access_times[request_id] = time.time()
            self.total_hits += 1

            return dict(layers)

    def remove_layer(self, request_id: str, layer_id: int):
        with self.lock:
            layers = self.cache.get(request_id)

            if layers is None:
                return False

            removed = layers.pop(layer_id, None)

            if not layers:
                self.cache.pop(request_id, None)
                self.access_times.pop(request_id, None)

            return removed is not None

    def remove(self, request_id: str):
        with self.lock:
            removed = self.cache.pop(request_id, None)
            self.access_times.pop(request_id, None)

            return removed is not None

    def clear(self):
        with self.lock:
            self.cache.clear()
            self.access_times.clear()

    def _evict_if_needed(self):
        if len(self.cache) < self.max_entries:
            return

        oldest_request = min(
            self.access_times,
            key=self.access_times.get,
        )

        self.cache.pop(oldest_request, None)
        self.access_times.pop(oldest_request, None)
        self.evictions += 1

    def get_statistics(self):
        with self.lock:
            total_layers = sum(
                len(layers)
                for layers in self.cache.values()
            )

            return {
                "requests_cached": len(self.cache),
                "layers_cached": total_layers,
                "total_insertions": self.total_insertions,
                "cache_hits": self.total_hits,
                "cache_misses": self.total_misses,
                "evictions": self.evictions,
                "max_entries": self.max_entries,
            }