import gc
import threading
from typing import Any, Dict, Optional


class MemoryManager:
    """
    Tracks allocated objects and provides CPU/GPU memory utilities.

    This manager tracks objects registered through this class.
    It does not account for every allocation made by PyTorch,
    Python, or other processes.
    """

    def __init__(self):
        self.allocations: Dict[str, Any] = {}
        self.lock = threading.RLock()

    def allocate(self, allocation_id: str, obj: Any):
        if not allocation_id:
            raise ValueError("allocation_id cannot be empty")

        with self.lock:
            if allocation_id in self.allocations:
                raise ValueError(
                    f"Allocation '{allocation_id}' already exists."
                )

            self.allocations[allocation_id] = obj

        return {
            "allocation_id": allocation_id,
            "success": True,
        }

    def get(self, allocation_id: str) -> Optional[Any]:
        with self.lock:
            return self.allocations.get(allocation_id)

    def release(self, allocation_id: str):
        with self.lock:
            obj = self.allocations.pop(allocation_id, None)

        if obj is None:
            return False

        del obj
        gc.collect()

        return True

    def clear(self):
        with self.lock:
            self.allocations.clear()

        gc.collect()

        try:
            import torch

            if torch.cuda.is_available():
                torch.cuda.empty_cache()

        except ImportError:
            pass

    def get_cpu_memory(self):
        try:
            import psutil

            process = psutil.Process()

            memory = process.memory_info()

            return {
                "rss_bytes": memory.rss,
                "rss_mb": round(memory.rss / (1024 ** 2), 2),
                "vms_bytes": memory.vms,
                "vms_mb": round(memory.vms / (1024 ** 2), 2),
            }

        except ImportError:
            return {
                "error": "Install psutil to monitor CPU memory."
            }

    def get_gpu_memory(self):
        try:
            import torch

            if not torch.cuda.is_available():
                return {
                    "available": False,
                    "devices": [],
                }

            devices = []

            for index in range(torch.cuda.device_count()):
                properties = torch.cuda.get_device_properties(index)

                allocated = torch.cuda.memory_allocated(index)
                reserved = torch.cuda.memory_reserved(index)

                devices.append({
                    "device_id": index,
                    "device_name": properties.name,
                    "total_memory_mb": round(
                        properties.total_memory / (1024 ** 2), 2
                    ),
                    "allocated_memory_mb": round(
                        allocated / (1024 ** 2), 2
                    ),
                    "reserved_memory_mb": round(
                        reserved / (1024 ** 2), 2
                    ),
                })

            return {
                "available": True,
                "devices": devices,
            }

        except ImportError:
            return {
                "available": False,
                "error": "Install PyTorch to monitor GPU memory.",
            }

    def get_statistics(self):
        with self.lock:
            allocation_ids = list(self.allocations.keys())

        return {
            "tracked_allocations": len(allocation_ids),
            "allocation_ids": allocation_ids,
            "cpu_memory": self.get_cpu_memory(),
            "gpu_memory": self.get_gpu_memory(),
        }