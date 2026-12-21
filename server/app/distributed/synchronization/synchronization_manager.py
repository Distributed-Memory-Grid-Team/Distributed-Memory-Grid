import asyncio
import logging

from app.distributed.synchronization.distributed_barrier import (
    DistributedBarrier,
)
from app.distributed.synchronization.collective_coordinator import (
    CollectiveCoordinator,
)
from app.distributed.synchronization.state_synchronizer import (
    StateSynchronizer,
)

logger = logging.getLogger(__name__)


class SynchronizationManager:
    def __init__(
        self,
        participants: list[str],
        initial_state: dict | None = None,
    ):
        if not participants:
            raise ValueError("At least one participant is required")

        self.barrier = DistributedBarrier(participants)

        self.collective_coordinator = CollectiveCoordinator(
            participants
        )

        self.state_synchronizer = StateSynchronizer(
            initial_state=initial_state
        )

        self._running = False
        self._lock = asyncio.Lock()

    async def start(self) -> None:
        async with self._lock:
            if self._running:
                return

            await self.state_synchronizer.start()

            try:
                await self.collective_coordinator.start()
            except Exception:
                await self.state_synchronizer.stop()
                raise

            self._running = True

            logger.info("Synchronization manager started")

    async def stop(self) -> None:
        async with self._lock:
            if not self._running:
                return

            errors = []

            try:
                await self.collective_coordinator.stop()
            except Exception as exc:
                errors.append(exc)
                logger.exception(
                    "Failed to stop collective coordinator"
                )

            try:
                await self.state_synchronizer.stop()
            except Exception as exc:
                errors.append(exc)
                logger.exception(
                    "Failed to stop state synchronizer"
                )

            self._running = False

            logger.info("Synchronization manager stopped")

            if errors:
                raise RuntimeError(
                    "One or more synchronization components "
                    "failed to stop"
                ) from errors[0]

    async def wait_for_all(
        self,
        participant_id: str,
        timeout: float | None = None,
    ) -> int:
        if not self._running:
            raise RuntimeError(
                "Synchronization manager is not running"
            )

        return await self.barrier.wait(
            participant_id=participant_id,
            timeout=timeout,
        )

    async def synchronize_state(
        self,
        changes: dict,
        expected_version: int | None = None,
    ) -> int:
        if not self._running:
            raise RuntimeError(
                "Synchronization manager is not running"
            )

        return await self.state_synchronizer.update(
            changes=changes,
            expected_version=expected_version,
        )

    async def get_status(self) -> dict:
        return {
            "running": self._running,
            "barrier": await self.barrier.get_status(),
            "collective": (
                await self.collective_coordinator.get_status()
            ),
            "state": (
                await self.state_synchronizer.get_status()
            ),
        }