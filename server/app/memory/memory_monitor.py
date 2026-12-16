import threading
import time
from typing import Dict, Optional


class MemoryMonitor:
    """
    Monitors process memory and available system/GPU memory.

    Supports snapshots and optional background monitoring.
    """

    def __init__(self, interval: float = 5.0):
        if interval <= 0:
            raise ValueError("interval must be positive")

        self.interval = interval

        self.history = []
        self.max_history = 1000

        self.running = False
        self.monitor_thread: Optional[threading.Thread] = None
        self.stop_event = threading.Event()

        self.lock = threading.RLock()

    def collect_snapshot(self) -> Dict:
        snapshot = {
            "timestamp": time.time(),
            "cpu": self._get_cpu_memory(),
            "gpu": self._get_gpu_memory(),
        }

        with self.lock:
            self.history.append(snapshot)

            if len(self.history) > self.max_history:
                self.history.pop(0)

        return snapshot

    def _get_cpu_memory(self):
        try:
            import psutil

            process = psutil.Process()
            process_memory = process.memory_info()
            system_memory = psutil.virtual_memory()

            return {
                "process_rss_mb": round(
                    process_memory.rss / (1024 ** 2), 2
                ),
                "process_vms_mb": round(
                    process_memory.vms / (1024 ** 2), 2
                ),
                "system_total_mb": round(
                    system_memory.total / (1024 ** 2), 2
                ),
                "system_available_mb": round(
                    system_memory.available / (1024 ** 2), 2
                ),
                "system_percent_used": system_memory.percent,
            }

        except ImportError:
            return {
                "error": "Install psutil to collect CPU memory metrics."
            }

    def _get_gpu_memory(self):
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
                    "name": properties.name,
                    "total_mb": round(
                        properties.total_memory / (1024 ** 2), 2
                    ),
                    "allocated_mb": round(
                        allocated / (1024 ** 2), 2
                    ),
                    "reserved_mb": round(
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
                "error": "PyTorch is not installed.",
            }

    def _monitor_loop(self):
        while not self.stop_event.is_set():
            try:
                self.collect_snapshot()
            except Exception:
                pass

            self.stop_event.wait(self.interval)

    def start(self):
        if self.running:
            return

        self.running = True
        self.stop_event.clear()

        self.monitor_thread = threading.Thread(
            target=self._monitor_loop,
            name="MemoryMonitor",
            daemon=True,
        )

        self.monitor_thread.start()

    def stop(self):
        if not self.running:
            return

        self.running = False
        self.stop_event.set()

        if self.monitor_thread:
            self.monitor_thread.join(timeout=self.interval + 2)
            self.monitor_thread = None

    def get_latest(self):
        with self.lock:
            if not self.history:
                return None

            return self.history[-1]

    def get_history(self, limit: int = 100):
        if limit < 1:
            raise ValueError("limit must be at least 1")

        with self.lock:
            return list(self.history[-limit:])

    def get_status(self):
        with self.lock:
            return {
                "running": self.running,
                "interval_seconds": self.interval,
                "history_count": len(self.history),
                "latest": (
                    self.history[-1]
                    if self.history
                    else None
                ),
            }