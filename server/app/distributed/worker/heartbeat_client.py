
import asyncio
import logging
import random
import time
from datetime import datetime, timezone
from typing import Any, Awaitable, Callable

logger = logging.getLogger(__name__)

HeartbeatSender = Callable[[dict[str, Any]], Awaitable[Any]]


class HeartbeatClient:
    """
    Periodically sends worker heartbeat metadata to the master.

    The sender is an async callable that accepts a heartbeat payload.
    Connect it to the actual gRPC stub generated from inference.proto.
    """

    def __init__(
        self,
        worker_id: str,
        master_address: str,
        sender: HeartbeatSender,
        heartbeat_interval: float = 10.0,
        retry_interval: float = 2.0,
        max_retry_interval: float = 30.0,
        request_timeout: float = 5.0,
        metadata: dict[str, Any] | None = None,
    ):
        if not worker_id:
            raise ValueError("worker_id cannot be empty")

        if not master_address:
            raise ValueError("master_address cannot be empty")

        if not callable(sender):
            raise TypeError("sender must be an async callable")

        if heartbeat_interval <= 0:
            raise ValueError("heartbeat_interval must be greater than zero")

        if retry_interval <= 0 or max_retry_interval <= 0:
            raise ValueError("Retry intervals must be greater than zero")

        if request_timeout <= 0:
            raise ValueError("request_timeout must be greater than zero")

        self.worker_id = worker_id
        self.master_address = master_address
        self.sender = sender

        self.heartbeat_interval = heartbeat_interval
        self.retry_interval = retry_interval
        self.max_retry_interval = max_retry_interval
        self.request_timeout = request_timeout

        self.metadata = metadata or {}

        self._task: asyncio.Task | None = None
        self._stop_event = asyncio.Event()
        self._send_lock = asyncio.Lock()

        self._running = False
        self._connected = False

        self._last_successful_heartbeat: datetime | None = None
        self._last_failed_heartbeat: datetime | None = None

        self._successful_heartbeats = 0
        self._failed_heartbeats = 0
        self._consecutive_failures = 0

        self._started_at: datetime | None = None

    async def start(self) -> None:
        if self._running:
            logger.warning(
                "Heartbeat client already running for %s",
                self.worker_id,
            )
            return

        self._stop_event.clear()
        self._running = True
        self._started_at = datetime.now(timezone.utc)

        self._task = asyncio.create_task(
            self._heartbeat_loop(),
            name=f"heartbeat-{self.worker_id}",
        )

        logger.info(
            "Heartbeat client started for worker %s -> %s",
            self.worker_id,
            self.master_address,
        )

    async def stop(self) -> None:
        if not self._running:
            return

        logger.info(
            "Stopping heartbeat client for worker %s",
            self.worker_id,
        )

        self._running = False
        self._stop_event.set()

        if self._task is not None:
            self._task.cancel()

            try:
                await self._task
            except asyncio.CancelledError:
                pass
            finally:
                self._task = None

        self._connected = False

        logger.info(
            "Heartbeat client stopped for worker %s",
            self.worker_id,
        )

    def _build_payload(self) -> dict[str, Any]:
        return {
            "node_id": self.worker_id,
            "worker_id": self.worker_id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "timestamp_unix": time.time(),
            "status": "active",
            "metadata": dict(self.metadata),
        }

    async def send_heartbeat(self) -> bool:
        """
        Send one heartbeat.

        Returns True on success and False on communication failure.
        """
        async with self._send_lock:
            if not self._running:
                return False

            payload = self._build_payload()

            try:
                await asyncio.wait_for(
                    self.sender(payload),
                    timeout=self.request_timeout,
                )

                self._connected = True
                self._consecutive_failures = 0
                self._successful_heartbeats += 1
                self._last_successful_heartbeat = (
                    datetime.now(timezone.utc)
                )

                logger.debug(
                    "Heartbeat sent successfully: %s",
                    self.worker_id,
                )

                return True

            except asyncio.CancelledError:
                raise

            except Exception:
                self._connected = False
                self._consecutive_failures += 1
                self._failed_heartbeats += 1
                self._last_failed_heartbeat = (
                    datetime.now(timezone.utc)
                )

                logger.exception(
                    "Heartbeat failed for worker %s",
                    self.worker_id,
                )

                return False

    async def _heartbeat_loop(self) -> None:
        retry_delay = self.retry_interval

        try:
            while not self._stop_event.is_set():
                success = await self.send_heartbeat()

                if success:
                    retry_delay = self.retry_interval
                    delay = self.heartbeat_interval
                else:
                    # Exponential backoff with jitter.
                    delay = min(
                        retry_delay,
                        self.max_retry_interval,
                    )
                    delay *= random.uniform(0.8, 1.2)

                    retry_delay = min(
                        retry_delay * 2,
                        self.max_retry_interval,
                    )

                try:
                    await asyncio.wait_for(
                        self._stop_event.wait(),
                        timeout=delay,
                    )
                except asyncio.TimeoutError:
                    continue

        except asyncio.CancelledError:
            logger.debug(
                "Heartbeat loop cancelled for %s",
                self.worker_id,
            )
            raise

        except Exception:
            self._running = False
            self._connected = False

            logger.exception(
                "Unexpected heartbeat loop failure for %s",
                self.worker_id,
            )

    def update_metadata(self, changes: dict[str, Any]) -> None:
        if not isinstance(changes, dict):
            raise TypeError("changes must be a dictionary")

        self.metadata.update(changes)

    def get_status(self) -> dict[str, Any]:
        return {
            "worker_id": self.worker_id,
            "master_address": self.master_address,
            "running": self._running,
            "connected": self._connected,
            "heartbeat_interval": self.heartbeat_interval,
            "last_successful_heartbeat": (
                self._last_successful_heartbeat.isoformat()
                if self._last_successful_heartbeat
                else None
            ),
            "last_failed_heartbeat": (
                self._last_failed_heartbeat.isoformat()
                if self._last_failed_heartbeat
                else None
            ),
            "successful_heartbeats": self._successful_heartbeats,
            "failed_heartbeats": self._failed_heartbeats,
            "consecutive_failures": self._consecutive_failures,
            "started_at": (
                self._started_at.isoformat()
                if self._started_at
                else None
            ),
        }

    async def __aenter__(self):
        await self.start()
        return self

    async def __aexit__(self, exc_type, exc_value, traceback):
        await self.stop()
