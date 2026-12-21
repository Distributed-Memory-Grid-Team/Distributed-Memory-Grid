import asyncio
import logging
from typing import Iterable

logger = logging.getLogger(__name__)


class BrokenBarrierError(RuntimeError):
    """Raised when a barrier generation is broken."""


class DistributedBarrier:
    """
    Async barrier for participants within one Python process/event loop.

    This is not a network-wide barrier by itself. For multiple machines,
    invoke wait() only after receiving each worker's arrival over gRPC.
    """

    def __init__(self, participants: Iterable[str]):
        participant_list = list(participants)

        if not participant_list:
            raise ValueError("At least one participant is required")

        if any(not item for item in participant_list):
            raise ValueError("Participant IDs cannot be empty")

        if len(set(participant_list)) != len(participant_list):
            raise ValueError("Participant IDs must be unique")

        self._participants = frozenset(participant_list)
        self._arrived: set[str] = set()
        self._generation = 0
        self._broken_generations: set[int] = set()
        self._condition = asyncio.Condition()

    @property
    def participant_count(self) -> int:
        return len(self._participants)

    @property
    def generation(self) -> int:
        return self._generation

    async def wait(
        self,
        participant_id: str,
        timeout: float | None = None,
    ) -> int:
        if participant_id not in self._participants:
            raise ValueError(
                f"Unknown participant: {participant_id}"
            )

        if timeout is not None and timeout <= 0:
            raise ValueError("timeout must be greater than zero")

        async def _wait_for_generation() -> int:
            async with self._condition:
                generation = self._generation

                if generation in self._broken_generations:
                    raise BrokenBarrierError(
                        f"Barrier generation {generation} is broken"
                    )

                if participant_id in self._arrived:
                    raise RuntimeError(
                        f"{participant_id} already arrived "
                        f"in generation {generation}"
                    )

                self._arrived.add(participant_id)

                logger.debug(
                    "Participant %s arrived at generation %s",
                    participant_id,
                    generation,
                )

                if self._arrived == self._participants:
                    self._arrived.clear()
                    self._generation += 1
                    self._condition.notify_all()

                    logger.debug(
                        "Barrier generation %s completed",
                        generation,
                    )
                    return self._generation

                try:
                    await self._condition.wait_for(
                        lambda: self._generation != generation
                        or generation in self._broken_generations
                    )
                except asyncio.CancelledError:
                    self._broken_generations.add(generation)
                    self._arrived.clear()
                    self._condition.notify_all()
                    raise

                if generation in self._broken_generations:
                    raise BrokenBarrierError(
                        f"Barrier generation {generation} was broken"
                    )

                return self._generation

        try:
            if timeout is None:
                return await _wait_for_generation()

            return await asyncio.wait_for(
                _wait_for_generation(),
                timeout=timeout,
            )

        except asyncio.TimeoutError as exc:
            async with self._condition:
                if self._generation == generation:
                    self._broken_generations.add(generation)
                    self._arrived.clear()
                    self._condition.notify_all()

            raise BrokenBarrierError(
                f"Barrier timed out for generation {self._generation}"
            ) from exc

    async def reset(self) -> None:
        async with self._condition:
            self._arrived.clear()
            self._broken_generations.clear()
            self._generation += 1
            self._condition.notify_all()

            logger.info(
                "Barrier reset to generation %s",
                self._generation,
            )

    async def get_status(self) -> dict:
        async with self._condition:
            return {
                "participant_count": self.participant_count,
                "participants": sorted(self._participants),
                "arrived": sorted(self._arrived),
                "generation": self._generation,
                "broken_generations": sorted(
                    self._broken_generations
                ),
            }