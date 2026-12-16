import os
import time
import platform
from typing import Any

import psutil


class ResourceMonitor:
    def __init__(self):
        self.process = psutil.Process(os.getpid())
        self.start_time = time.time()

    def get_cpu_usage(self) -> dict[str, Any]:
        return {
            "system_cpu_percent": psutil.cpu_percent(interval=0.1),
            "process_cpu_percent": self.process.cpu_percent(interval=None),
            "logical_cores": psutil.cpu_count(logical=True),
        }

    def get_memory_usage(self) -> dict[str, Any]:
        system_memory = psutil.virtual_memory()
        process_memory = self.process.memory_info()

        return {
            "system_total_mb": round(
                system_memory.total / (1024 ** 2), 2
            ),
            "system_available_mb": round(
                system_memory.available / (1024 ** 2), 2
            ),
            "system_percent": system_memory.percent,
            "process_rss_mb": round(
                process_memory.rss / (1024 ** 2), 2
            ),
            "process_vms_mb": round(
                process_memory.vms / (1024 ** 2), 2
            ),
        }

    def get_disk_usage(self) -> dict[str, Any]:
        path = "C:\\" if platform.system() == "Windows" else "/"
        disk = psutil.disk_usage(path)

        return {
            "total_gb": round(disk.total / (1024 ** 3), 2),
            "used_gb": round(disk.used / (1024 ** 3), 2),
            "free_gb": round(disk.free / (1024 ** 3), 2),
            "usage_percent": disk.percent,
        }

    def get_gpu_usage(self) -> dict[str, Any]:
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

                devices.append({
                    "device_id": index,
                    "name": properties.name,
                    "total_memory_mb": round(
                        properties.total_memory / (1024 ** 2), 2
                    ),
                    "allocated_memory_mb": round(
                        torch.cuda.memory_allocated(index) / (1024 ** 2),
                        2,
                    ),
                    "reserved_memory_mb": round(
                        torch.cuda.memory_reserved(index) / (1024 ** 2),
                        2,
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

    def get_all_resources(self) -> dict[str, Any]:
        return {
            "timestamp": time.time(),
            "uptime_seconds": round(
                time.time() - self.start_time, 2
            ),
            "cpu": self.get_cpu_usage(),
            "memory": self.get_memory_usage(),
            "disk": self.get_disk_usage(),
            "gpu": self.get_gpu_usage(),
        }