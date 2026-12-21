import asyncio
import logging
from dataclasses import dataclass, field
from typing import Any, Callable

logger = logging.getLogger(__name__)

Reducer = Callable[[list[Any]], Any]


@dataclass
class _CollectiveRound:
    operation: str
    round_id: int
    participants: frozenset[str]
    future: asyncio.Future
    values: dict[str, Any] = field(default_factory=dict)


class CollectiveCoordinator:
    """
    Coordinates collective operations inside one process.

    Cross-machine submissions must be forwarded to this coordinator
    through the application's gRPC service.
    """

    def __init__(self, participants: list[str]):
        if not participants:
            raise ValueError("At least one participant is required")

        if any(not item for item in participants):
            raise ValueError("Participant IDs cannot be empty")

        if len(set(participants)) != len(participants):
            raise ValueError("Participant IDs must be unique")

        self._participants = frozenset(participants)
        self._rounds: dict[tuple[str, int], _CollectiveRound] = {}
        self._next_round: dict[str, int] = {}
        self._lock = asyncio.Lock()
        self._running = False

    async def start(self) -> None:
        self._running = True
        logger.info("Collective coordinator started")

    async def stop(self) -> None:
        async with self._lock:
            self._running = False

            for round_state in self._rounds.values():
                if not round_state.future.done():
                    round_state.future.set_exception(
                        RuntimeError(
                            "Collective coordinator stopped"
                        )
                    )

            self._rounds.clear()

        logger.info("Collective coordinator stopped")

    async def submit(
        self,
        operation: str,
        participant_id: str,
        value: Any,
        reducer: Reducer,
        timeout: float | None = None,
    ) -> Any:
        if not self._running:
            raise RuntimeError(
                "Collective coordinator is not running"
            )

        if not operation:
            raise ValueError("operation cannot be empty")

        if participant_id not in self._participants:
            raise ValueError(
                f"Unknown participant: {participant_id}"
            )

        if not callable(reducer):
            raise TypeError("reducer must be callable")

        if timeout is not None and timeout <= 0:
            raise ValueError("timeout must be greater than zero")

        async with self._lock:
            round_id = self._next_round.get(operation, 0)
            key = (operation, round_id)

            round_state = self._rounds.get(key)

            if round_state is None:
                round_state = _CollectiveRound(
                    operation=operation,
                    round_id=round_id,
                    participants=self._participants,
                    future=asyncio.get_running_loop().create_future(),
                )
                self._rounds[key] = round_state

            if participant_id in round_state.values:
                raise RuntimeError(
                    f"{participant_id} already submitted "
                    f"for {operation} round {round_id}"
                )

            round_state.values[participant_id] = value

            logger.debug(
                "%s submitted to %s round %s (%s/%s)",
                participant_id,
                operation,
                round_id,
                len(round_state.values),
                len(self._participants),
            )

            if set(round_state.values) == set(self._participants):
                try:
                    ordered_values = [
                        round_state.values[node_id]
                        for node_id in sorted(self._participants)
                    ]

                    result = reducer(ordered_values)

                    if asyncio.iscoroutine(result):
                        raise TypeError(
                            "Reducer must be synchronous"
                        )

                    if not round_state.future.done():
                        round_state.future.set_result(result)

                except Exception as exc:
                    if not round_state.future.done():
                        round_state.future.set_exception(exc)

                self._rounds.pop(key, None)
                self._next_round[operation] = round_id + 1

            future = round_state.future

        try:
            if timeout is None:
                return await asyncio.shield(future)

            return await asyncio.wait_for(
                asyncio.shield(future),
                timeout=timeout,
            )

        except asyncio.TimeoutError:
            async with self._lock:
                current = self._rounds.get(key)

                if current is round_state:
                    self._rounds.pop(key, None)
                    self._next_round[operation] = round_id + 1

                    if not future.done():
                        future.set_exception(
                            TimeoutError(
                                f"Collective operation '{operation}' "
                                f"round {round_id} timed out"
                            )
                        )

            raise TimeoutError(
                f"Collective operation '{operation}' "
                f"round {round_id} timed out"
            )

    async def get_status(self) -> dict:
        async with self._lock:
            return {
                "running": self._running,
                "participants": sorted(self._participants),
                "pending_rounds": [
                    {
                        "operation": item.operation,
                        "round_id": item.round_id,
                        "submitted": sorted(item.values.keys()),
                        "waiting_for": sorted(
                            set(item.participants) - set(item.values)
                        ),
                    }
                    for item in self._rounds.values()
                ],
            }