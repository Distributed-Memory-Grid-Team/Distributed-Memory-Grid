
"""
Application Lifecycle Management
Distributed Memory Grid for Real-Time LLM Inference.

Responsibilities:
- Initialize application resources.
- Start distributed services.
- Manage background asyncio tasks.
- Handle graceful shutdown.
- Release resources safely.
"""

import asyncio
import logging
from contextlib import AsyncExitStack
from typing import Any, Optional

logger = logging.getLogger(__name__)


class ApplicationLifecycle:
    """
    Manages startup and shutdown of application components.

    Components can expose:
        async def start()
        async def stop()

    Synchronous start/stop methods are also supported.
    """

    def __init__(self) -> None:
        self._components: list[Any] = []
        self._background_tasks: set[asyncio.Task] = set()
        self._exit_stack = AsyncExitStack()

        self._started = False
        self._stopping = False
        self._lock = asyncio.Lock()

    @property
    def is_started(self) -> bool:
        return self._started

    @property
    def is_stopping(self) -> bool:
        return self._stopping

    def register_component(self, component: Any) -> None:
        """
        Register a component before application startup.
        Components are stopped in reverse registration order.
        """
        if self._started:
            raise RuntimeError(
                "Cannot register components after startup."
            )

        self._components.append(component)

    def create_background_task(
        self,
        coroutine,
        name: Optional[str] = None,
    ) -> asyncio.Task:
        """
        Create and track a background asyncio task.
        """
        if self._stopping:
            raise RuntimeError(
                "Cannot create tasks during shutdown."
            )

        task = asyncio.create_task(
            coroutine,
            name=name,
        )

        self._background_tasks.add(task)

        task.add_done_callback(
            self._background_tasks.discard
        )

        return task

    async def _invoke(self, component: Any, method_name: str) -> None:
        """
        Execute a component lifecycle method.
        """
        method = getattr(component, method_name, None)

        if method is None:
            return

        result = method()

        if asyncio.iscoroutine(result) or asyncio.isfuture(result):
            await result

    async def startup(self) -> None:
        """
        Initialize all registered components.
        """
        async with self._lock:
            if self._started:
                return

            if self._stopping:
                raise RuntimeError(
                    "Application is shutting down."
                )

            logger.info(
                "Starting Distributed Memory Grid..."
            )

            started_components = []

            try:
                for component in self._components:
                    await self._invoke(component, "start")
                    started_components.append(component)

                    logger.info(
                        "Started component: %s",
                        component.__class__.__name__,
                    )

                self._started = True

                logger.info(
                    "Distributed Memory Grid startup completed."
                )

            except Exception:
                logger.exception(
                    "Application startup failed."
                )

                for component in reversed(started_components):
                    try:
                        await self._invoke(component, "stop")
                    except Exception:
                        logger.exception(
                            "Failed to rollback component: %s",
                            component.__class__.__name__,
                        )

                raise

    async def shutdown(self) -> None:
        """
        Gracefully stop application components and tasks.
        """
        async with self._lock:
            if self._stopping:
                return

            self._stopping = True

            logger.info(
                "Shutting down Distributed Memory Grid..."
            )

            # Cancel background tasks.
            tasks = list(self._background_tasks)

            for task in tasks:
                if not task.done():
                    task.cancel()

            if tasks:
                await asyncio.gather(
                    *tasks,
                    return_exceptions=True,
                )

            self._background_tasks.clear()

            # Stop components in reverse order.
            for component in reversed(self._components):
                try:
                    await self._invoke(component, "stop")

                    logger.info(
                        "Stopped component: %s",
                        component.__class__.__name__,
                    )

                except Exception:
                    logger.exception(
                        "Error stopping component: %s",
                        component.__class__.__name__,
                    )

            try:
                await self._exit_stack.aclose()
            except Exception:
                logger.exception(
                    "Error closing application resources."
                )

            self._started = False

            logger.info(
                "Distributed Memory Grid shutdown completed."
            )


def create_lifecycle() -> ApplicationLifecycle:
    """
    Factory function for application lifecycle management.
    """
    return ApplicationLifecycle()
