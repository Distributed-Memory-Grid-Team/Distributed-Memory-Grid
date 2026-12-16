import asyncio
import time
from datetime import datetime, timezone

from app.core.logging import logger


class WorkerMonitor:
    """
    Monitors worker resources and heartbeat information.
    """

    def __init__(
        self,
        worker_id: str,
        worker_manager=None,
        heartbeat_interval: int = 10,
    ):
        self.worker_id = worker_id
        self.worker_manager = worker_manager
        self.heartbeat_interval = heartbeat_interval

        self.running = False
        self._monitor_task = None
        self.last_heartbeat = None
        self.started_at = time.time()

    def collect_metrics(self):
        try:
            import psutil

            cpu_usage = psutil.cpu_percent(interval=None)
            memory = psutil.virtual_memory()

            metrics = {
                "cpu_usage_percent": cpu_usage,
                "memory_usage_percent": memory.percent,
                "total_memory_mb": round(
                    memory.total / (1024 * 1024), 2
                ),
                "available_memory_mb": round(
                    memory.available / (1024 * 1024), 2
                ),
            }

        except ImportError:
            metrics = {
                "cpu_usage_percent": 0.0,
                "memory_usage_percent": 0.0,
                "total_memory_mb": 0.0,
                "available_memory_mb": 0.0,
            }

        except Exception:
            logger.exception("Worker metrics collection failed.")

            metrics = {
                "cpu_usage_percent": 0.0,
                "memory_usage_percent": 0.0,
                "total_memory_mb": 0.0,
                "available_memory_mb": 0.0,
            }

        if self.worker_manager is not None:
            statistics = self.worker_manager.get_statistics()

            metrics.update({
                "active_tasks": statistics["active_tasks"],
                "completed_tasks": statistics["completed_tasks"],
                "failed_tasks": statistics["failed_tasks"],
            })

        return metrics

    def heartbeat(self):
        self.last_heartbeat = datetime.now(timezone.utc)

        return {
            "worker_id": self.worker_id,
            "status": "active",
            "last_heartbeat": self.last_heartbeat.isoformat(),
            "metrics": self.collect_metrics(),
        }

    async def start(self, callback=None):
        if self.running:
            return

        self.running = True

        async def monitor_loop():
            while self.running:
                try:
                    data = self.heartbeat()

                    if callback is not None:
                        result = callback(data)

                        if hasattr(result, "__await__"):
                            await result

                    logger.debug(
                        "Worker heartbeat: %s",
                        self.worker_id,
                    )

                except Exception:
                    logger.exception(
                        "Worker monitor failed: %s",
                        self.worker_id,
                    )

                await asyncio.sleep(self.heartbeat_interval)

        self._monitor_task = asyncio.create_task(monitor_loop())

        logger.info("Worker monitor started: %s", self.worker_id)

    async def stop(self):
        self.running = False

        if self._monitor_task is not None:
            self._monitor_task.cancel()

            try:
                await self._monitor_task
            except asyncio.CancelledError:
                pass

            self._monitor_task = None

        logger.info("Worker monitor stopped: %s", self.worker_id)

    def get_uptime(self):
        return round(time.time() - self.started_at, 2)