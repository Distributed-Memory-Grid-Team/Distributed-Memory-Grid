import asyncio
import inspect
import logging
from typing import Any

from app.distributed.runtime.node_context import NodeContext

logger = logging.getLogger(__name__)


class ClusterRuntime:
    def __init__(
        self,
        context: NodeContext,
        components: list[tuple[str, Any]] | None = None,
    ):
        self.context = context
        self.components = components or []

        self._started_components: list[tuple[str, Any]] = []
        self._lock = asyncio.Lock()
        self._running = False

    @staticmethod
    async def _invoke(component: Any, method_name: str) -> None:
        method = getattr(component, method_name, None)

        if method is None:
            return

        if not callable(method):
            raise TypeError(
                f"{method_name} must be callable on {type(component).__name__}"
            )

        result = method()

        if inspect.isawaitable(result):
            await result

    def add_component(self, name: str, component: Any) -> None:
        if self._running:
            raise RuntimeError(
                "Cannot add components while the runtime is running"
            )

        if any(existing_name == name for existing_name, _ in self.components):
            raise ValueError(f"Component '{name}' already exists")

        self.components.append((name, component))
        self.context.register_component(name, component)

    async def start(self) -> None:
        async with self._lock:
            if self._running:
                logger.info(
                    "%s runtime is already running",
                    self.context.node_id,
                )
                return

            self._started_components.clear()

            try:
                for name, component in self.components:
                    logger.info("Starting component: %s", name)

                    await self._invoke(component, "start")
                    self._started_components.append((name, component))

                self._running = True
                self.context.mark_started()

                logger.info(
                    "%s runtime started successfully",
                    self.context.node_id,
                )

            except Exception:
                logger.exception("Runtime startup failed")

                for name, component in reversed(
                    self._started_components
                ):
                    try:
                        logger.info(
                            "Rolling back component: %s",
                            name,
                        )
                        await self._invoke(component, "stop")
                    except Exception:
                        logger.exception(
                            "Failed to roll back component: %s",
                            name,
                        )

                self._started_components.clear()
                self._running = False
                self.context.mark_stopped()

                raise

    async def stop(self) -> None:
        async with self._lock:
            if not self._running and not self._started_components:
                return

            logger.info(
                "Stopping runtime: %s",
                self.context.node_id,
            )

            errors = []

            for name, component in reversed(
                self._started_components
            ):
                try:
                    logger.info("Stopping component: %s", name)
                    await self._invoke(component, "stop")
                except Exception as exc:
                    errors.append((name, exc))
                    logger.exception(
                        "Failed to stop component: %s",
                        name,
                    )

            self._started_components.clear()
            self._running = False
            self.context.mark_stopped()

            if errors:
                failed_names = ", ".join(
                    name for name, _ in errors
                )
                raise RuntimeError(
                    f"Runtime shutdown had errors in: {failed_names}"
                ) from errors[0][1]

            logger.info(
                "%s runtime stopped successfully",
                self.context.node_id,
            )

    @property
    def is_running(self) -> bool:
        return self._running

    def get_status(self) -> dict:
        return {
            "runtime_running": self._running,
            "node": self.context.get_status(),
            "started_components": [
                name for name, _ in self._started_components
            ],
        }