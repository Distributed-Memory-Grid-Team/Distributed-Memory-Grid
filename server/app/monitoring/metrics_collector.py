import time
import platform
from datetime import datetime, timezone
from typing import Any

import psutil


class MetricsCollector:
    def __init__(self):
        self.start_time = time.time()

    def collect_cpu_metrics(self) -> dict[str, Any]:
        return {
            "cpu_percent": psutil.cpu_percent(interval=0.1),
            "cpu_count": psutil.cpu_count(logical=True),
            "cpu_frequency_mhz": (
                psutil.cpu_freq().current if psutil.cpu_freq() else None
            ),
            "load_average": (
                list(psutil.getloadavg())
                if hasattr(psutil, "getloadavg")
                else None
            ),
        }

    def collect_memory_metrics(self) -> dict[str, Any]:
        memory = psutil.virtual_memory()
        swap = psutil.swap_memory()

        return {
            "total_mb": round(memory.total / (1024 ** 2), 2),
            "available_mb": round(memory.available / (1024 ** 2), 2),
            "used_mb": round(memory.used / (1024 ** 2), 2),
            "percent": memory.percent,
            "swap_total_mb": round(swap.total / (1024 ** 2), 2),
            "swap_used_mb": round(swap.used / (1024 ** 2), 2),
            "swap_percent": swap.percent,
        }

    def collect_disk_metrics(self) -> dict[str, Any]:
        disk = psutil.disk_usage("/" if platform.system() != "Windows" else "C:\\")

        return {
            "total_gb": round(disk.total / (1024 ** 3), 2),
            "used_gb": round(disk.used / (1024 ** 3), 2),
            "free_gb": round(disk.free / (1024 ** 3), 2),
            "percent": disk.percent,
        }

    def collect_network_metrics(self) -> dict[str, Any]:
        network = psutil.net_io_counters()

        return {
            "bytes_sent": network.bytes_sent,
            "bytes_received": network.bytes_recv,
            "packets_sent": network.packets_sent,
            "packets_received": network.packets_recv,
        }

    def collect_gpu_metrics(self) -> dict[str, Any]:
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
                "devices": [],
                "message": "PyTorch is not installed.",
            }

        except Exception as exc:
            return {
                "available": False,
                "devices": [],
                "error": str(exc),
            }

    def collect_all(self) -> dict[str, Any]:
        return {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "uptime_seconds": round(time.time() - self.start_time, 2),
            "cpu": self.collect_cpu_metrics(),
            "memory": self.collect_memory_metrics(),
            "disk": self.collect_disk_metrics(),
            "network": self.collect_network_metrics(),
            "gpu": self.collect_gpu_metrics(),
        }