
"""
Worker registration module.

Handles worker registration, registration retries, and deregistration
through an injected master communication function.
"""

import asyncio
import inspect
import logging
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Callable

logger = logging.getLogger(__name__)


class RegistrationStatus(str, Enum):
    UNREGISTERED = "unregistered"
    REGISTERING = "registering"
    REGISTERED = "registered"
    FAILED = "failed"
    DEREGISTERING = "deregistering"


class WorkerRegistrationError(RuntimeError):
    """Raised when worker registration fails."""


class WorkerRegistration:
    def __init__(
        self,
        worker_id: str,
        master_host: str,
        master_port: int,
        register_sender: Callable[..., Any],
        deregister_sender: Callable[..., Any] | None = None,
        metadata_provider: Callable[[], dict[str, Any]] | None = None,
        retry_interval: float = 5.0,
        max_retries: int = 5,
        request_timeout: float = 10.0,
        worker_host: str = "127.0.0.1",
        worker_port: int = 50052,
    ):
        if not worker_id:
            raise ValueError("worker_id cannot be empty")

        if not master_host:
            raise ValueError("master_host cannot be empty")

        if not 1 <= master_port <= 65535:
            raise ValueError("master_port must be between 1 and 65535")

        if not callable(register_sender):
            raise TypeError("register_sender must be callable")

        if retry_interval <= 0:
            raise ValueError("retry_interval must be positive")

        if max_retries < 1:
            raise ValueError("max_retries must be at least 1")

        if request_timeout <= 0:
            raise ValueError("request_timeout must be positive")

        self.worker_id = worker_id
        self.master_host = master_host
        self.master_port = master_port

        self.register_sender = register_sender
        self.deregister_sender = deregister_sender
        self.metadata_provider = metadata_provider

        self.retry_interval = retry_interval
        self.max_retries = max_retries
        self.request_timeout = request_timeout

        self.worker_host = worker_host
        self.worker_port = worker_port

        self.status = RegistrationStatus.UNREGISTERED
        self.registered_at: datetime | None = None
        self.last_attempt_at: datetime | None = None
        self.last_error: str | None = None
        self.attempt_count = 0

        self._lock = asyncio.Lock()

    async def _call_sender(
        self,
        sender: Callable[..., Any],
        *args: Any,
    ) -> Any:
        """Execute synchronous or asynchronous transport callbacks."""

        result = sender(*args)

        if inspect.isawaitable(result):
            return await asyncio.wait_for(
                result,
                timeout=self.request_timeout,
            )

        return result

    async def _build_metadata(self) -> dict[str, Any]:
        metadata = {
            "worker_id": self.worker_id,
            "host": self.worker_host,
            "port": self.worker_port,
            "status": "available",
            "registered_at": datetime.now(timezone.utc).isoformat(),
        }

        if self.metadata_provider is not None:
            extra = self.metadata_provider()

            if inspect.isawaitable(extra):
                extra = await asyncio.wait_for(
                    extra,
                    timeout=self.request_timeout,
                )

            if not isinstance(extra, dict):
                raise TypeError(
                    "metadata_provider must return a dictionary"
                )

            metadata.update(extra)

        # Preserve authoritative worker identity and endpoint.
        metadata["worker_id"] = self.worker_id
        metadata["host"] = self.worker_host
        metadata["port"] = self.worker_port

        return metadata

    async def register(self) -> bool:
        """
        Register the worker with the master.

        Retries registration up to max_retries times.
        Returns True when registration succeeds.
        """

        async with self._lock:
            if self.status == RegistrationStatus.REGISTERED:
                logger.info(
                    "Worker %s is already registered",
                    self.worker_id,
                )
                return True

            self.status = RegistrationStatus.REGISTERING
            self.last_error = None

            for attempt in range(1, self.max_retries + 1):
                self.attempt_count += 1
                self.last_attempt_at = datetime.now(timezone.utc)

                try:
                    metadata = await self._build_metadata()

                    response = await self._call_sender(
                        self.register_sender,
                        self.worker_id,
                        metadata,
                    )

                    if response is False or response is None:
                        raise WorkerRegistrationError(
                            "Master did not confirm worker registration"
                        )

                    if isinstance(response, dict):
                        accepted = response.get(
                            "success",
                            response.get("accepted", True),
                        )

                        if accepted is False:
                            raise WorkerRegistrationError(
                                response.get(
                                    "message",
                                    "Master rejected worker registration",
                                )
                            )

                    self.status = RegistrationStatus.REGISTERED
                    self.registered_at = datetime.now(timezone.utc)
                    self.last_error = None

                    logger.info(
                        "Worker %s registered with master %s:%s",
                        self.worker_id,
                        self.master_host,
                        self.master_port,
                    )

                    return True

                except asyncio.CancelledError:
                    self.status = RegistrationStatus.FAILED
                    raise

                except Exception as exc:
                    self.last_error = str(exc)

                    logger.warning(
                        "Registration attempt %s/%s failed for %s: %s",
                        attempt,
                        self.max_retries,
                        self.worker_id,
                        exc,
                    )

                    if attempt < self.max_retries:
                        await asyncio.sleep(self.retry_interval)

            self.status = RegistrationStatus.FAILED

            logger.error(
                "Worker %s registration failed after %s attempts",
                self.worker_id,
                self.max_retries,
            )

            return False

    async def deregister(self) -> bool:
        """Notify the master that this worker is leaving the cluster."""

        async with self._lock:
            if self.status == RegistrationStatus.UNREGISTERED:
                return True

            if self.deregister_sender is None:
                logger.warning(
                    "No deregistration transport configured for %s",
                    self.worker_id,
                )
                return False

            self.status = RegistrationStatus.DEREGISTERING

            try:
                metadata = {
                    "worker_id": self.worker_id,
                    "host": self.worker_host,
                    "port": self.worker_port,
                    "timestamp": datetime.now(
                        timezone.utc
                    ).isoformat(),
                }

                response = await self._call_sender(
                    self.deregister_sender,
                    self.worker_id,
                    metadata,
                )

                if response is False or response is None:
                    raise WorkerRegistrationError(
                        "Master did not confirm deregistration"
                    )

                if isinstance(response, dict):
                    accepted = response.get(
                        "success",
                        response.get("accepted", True),
                    )

                    if accepted is False:
                        raise WorkerRegistrationError(
                            response.get(
                                "message",
                                "Master rejected deregistration",
                            )
                        )

                self.status = RegistrationStatus.UNREGISTERED
                self.registered_at = None
                self.last_error = None

                logger.info(
                    "Worker %s deregistered successfully",
                    self.worker_id,
                )

                return True

            except asyncio.CancelledError:
                self.status = RegistrationStatus.REGISTERED
                raise

            except Exception as exc:
                self.status = RegistrationStatus.REGISTERED
                self.last_error = str(exc)

                logger.exception(
                    "Failed to deregister worker %s",
                    self.worker_id,
                )

                return False

    def is_registered(self) -> bool:
        return self.status == RegistrationStatus.REGISTERED

    def get_status(self) -> dict[str, Any]:
        return {
            "worker_id": self.worker_id,
            "master": f"{self.master_host}:{self.master_port}",
            "status": self.status.value,
            "is_registered": self.is_registered(),
            "registered_at": (
                self.registered_at.isoformat()
                if self.registered_at
                else None
            ),
            "last_attempt_at": (
                self.last_attempt_at.isoformat()
                if self.last_attempt_at
                else None
            ),
            "attempt_count": self.attempt_count,
            "last_error": self.last_error,
        }
