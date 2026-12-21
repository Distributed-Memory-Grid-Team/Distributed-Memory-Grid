import asyncio
import copy
import inspect
import logging
from collections.abc import Callable
from typing import Any

logger = logging.getLogger(__name__)

StateCallback = Callable[[dict[str, Any], int], Any]


class StateSynchronizer:
    def __init__(self, initial_state: dict[str, Any] | None = None):
        self._state = copy.deepcopy(initial_state or {})
        self._version = 0

        self._condition = asyncio.Condition()
        self._callbacks: list[StateCallback] = []
        self._running = False

    async def start(self) -> None:
        self._running = True
        logger.info("State synchronizer started")

    async def stop(self) -> None:
        self._running = False

        async with self._condition:
            self._condition.notify_all()

        logger.info("State synchronizer stopped")

    def subscribe(self, callback: StateCallback) -> None:
        if not callable(callback):
            raise TypeError("callback must be callable")

        if callback not in self._callbacks:
            self._callbacks.append(callback)

    def unsubscribe(self, callback: StateCallback) -> None:
        if callback in self._callbacks:
            self._callbacks.remove(callback)

    async def update(
        self,
        changes: dict[str, Any],
        expected_version: int | None = None,
    ) -> int:
        if not isinstance(changes, dict):
            raise TypeError("changes must be a dictionary")

        async with self._condition:
            if (
                expected_version is not None
                and expected_version != self._version
            ):
                raise RuntimeError(
                    f"State version conflict: expected "
                    f"{expected_version}, current {self._version}"
                )

            self._state.update(copy.deepcopy(changes))
            self._version += 1

            version = self._version
            snapshot = copy.deepcopy(self._state)

            self._condition.notify_all()

        await self._notify_callbacks(snapshot, version)

        return version

    async def replace(
        self,
        new_state: dict[str, Any],
        expected_version: int | None = None,
    ) -> int:
        if not isinstance(new_state, dict):
            raise TypeError("new_state must be a dictionary")

        async with self._condition:
            if (
                expected_version is not None
                and expected_version != self._version
            ):
                raise RuntimeError(
                    f"State version conflict: expected "
                    f"{expected_version}, current {self._version}"
                )

            self._state = copy.deepcopy(new_state)
            self._version += 1

            version = self._version
            snapshot = copy.deepcopy(self._state)

            self._condition.notify_all()

        await self._notify_callbacks(snapshot, version)

        return version

    async def apply_snapshot(
        self,
        snapshot: dict[str, Any],
        version: int,
    ) -> bool:
        if not isinstance(snapshot, dict):
            raise TypeError("snapshot must be a dictionary")

        if version < 0:
            raise ValueError("version cannot be negative")

        async with self._condition:
            if version <= self._version:
                return False

            self._state = copy.deepcopy(snapshot)
            self._version = version

            current_state = copy.deepcopy(self._state)
            self._condition.notify_all()

        await self._notify_callbacks(current_state, version)

        return True

    async def get_snapshot(self) -> dict[str, Any]:
        async with self._condition:
            return {
                "version": self._version,
                "state": copy.deepcopy(self._state),
            }

    async def get_value(self, key: str, default: Any = None) -> Any:
        async with self._condition:
            return copy.deepcopy(self._state.get(key, default))

    async def wait_for_version(
        self,
        target_version: int,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        if target_version < 0:
            raise ValueError("target_version cannot be negative")

        async def _wait() -> dict[str, Any]:
            async with self._condition:
                await self._condition.wait_for(
                    lambda: (
                        self._version >= target_version
                        or not self._running
                    )
                )

                if self._version < target_version:
                    raise RuntimeError(
                        "State synchronizer stopped before "
                        "the requested version was reached"
                    )

                return {
                    "version": self._version,
                    "state": copy.deepcopy(self._state),
                }

        if timeout is None:
            return await _wait()

        return await asyncio.wait_for(_wait(), timeout=timeout)

    async def _notify_callbacks(
        self,
        snapshot: dict[str, Any],
        version: int,
    ) -> None:
        for callback in list(self._callbacks):
            try:
                result = callback(
                    copy.deepcopy(snapshot),
                    version,
                )

                if inspect.isawaitable(result):
                    await result

            except Exception:
                logger.exception(
                    "State synchronization callback failed"
                )

    async def get_status(self) -> dict:
        async with self._condition:
            return {
                "running": self._running,
                "version": self._version,
                "state_keys": list(self._state.keys()),
                "subscriber_count": len(self._callbacks),
            }