import threading
from typing import Any, Dict, List, Optional


class MemoryPool:
    """
    Reusable object pool for reducing repeated allocation overhead.

    Objects are created using a supplied factory function.
    This generic pool can hold tensors, buffers, or other objects.
    """

    def __init__(
        self,
        factory,
        max_size: int = 32,
    ):
        if max_size < 1:
            raise ValueError("max_size must be at least 1")

        self.factory = factory
        self.max_size = max_size

        self.available: List[Any] = []
        self.in_use: Dict[int, Any] = {}

        self.lock = threading.RLock()

        self.total_created = 0
        self.total_acquired = 0
        self.total_released = 0

    def acquire(self):
        with self.lock:
            if self.available:
                obj = self.available.pop()
            else:
                if len(self.in_use) >= self.max_size:
                    raise RuntimeError(
                        "Memory pool capacity has been reached."
                    )

                obj = self.factory()
                self.total_created += 1

            object_id = id(obj)
            self.in_use[object_id] = obj
            self.total_acquired += 1

            return obj

    def release(self, obj: Any):
        with self.lock:
            object_id = id(obj)

            if object_id not in self.in_use:
                raise ValueError(
                    "Object does not belong to this pool "
                    "or has already been released."
                )

            pooled_object = self.in_use.pop(object_id)

            if len(self.available) < self.max_size:
                self.available.append(pooled_object)

            self.total_released += 1

    def clear(self):
        with self.lock:
            self.available.clear()

    def get_statistics(self):
        with self.lock:
            return {
                "available_objects": len(self.available),
                "objects_in_use": len(self.in_use),
                "total_created": self.total_created,
                "total_acquired": self.total_acquired,
                "total_released": self.total_released,
                "max_size": self.max_size,
            }

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.clear()