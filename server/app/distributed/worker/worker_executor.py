import inspect
import time
from typing import Any, Callable

from app.core.logging import logger


class WorkerExecutor:
    """
    Executes tasks assigned to a worker.

    Task handlers can be registered for different task types,
    such as inference, tokenization and model operations.
    """

    def __init__(self):
        self.handlers: dict[str, Callable] = {}
        self.active_tasks = 0
        self.completed_tasks = 0
        self.failed_tasks = 0

        self.register_handler(
            "echo",
            self._echo_handler,
        )

    def register_handler(
        self,
        task_type: str,
        handler: Callable,
    ):
        if not callable(handler):
            raise TypeError("Task handler must be callable.")

        self.handlers[task_type] = handler

        logger.info("Task handler registered: %s", task_type)

    def unregister_handler(self, task_type: str):
        self.handlers.pop(task_type, None)

    async def execute(
        self,
        task_type: str,
        payload: dict[str, Any],
    ) -> dict[str, Any]:

        handler = self.handlers.get(task_type)

        if handler is None:
            raise ValueError(
                f"No handler registered for task type '{task_type}'."
            )

        self.active_tasks += 1
        start_time = time.perf_counter()

        try:
            result = handler(payload)

            if inspect.isawaitable(result):
                result = await result

            elapsed_ms = (
                time.perf_counter() - start_time
            ) * 1000

            self.completed_tasks += 1

            logger.info(
                "Task executed: %s in %.2f ms",
                task_type,
                elapsed_ms,
            )

            return {
                "success": True,
                "task_type": task_type,
                "result": result,
                "execution_time_ms": round(elapsed_ms, 3),
            }

        except Exception as exc:
            self.failed_tasks += 1

            logger.exception(
                "Worker task execution failed: %s",
                task_type,
            )

            return {
                "success": False,
                "task_type": task_type,
                "error": str(exc),
            }

        finally:
            self.active_tasks = max(0, self.active_tasks - 1)

    @staticmethod
    def _echo_handler(payload: dict[str, Any]):
        """Basic handler for testing worker communication."""

        return {
            "message": "Task received by worker.",
            "received_payload": payload,
        }

    def get_statistics(self):
        return {
            "active_tasks": self.active_tasks,
            "completed_tasks": self.completed_tasks,
            "failed_tasks": self.failed_tasks,
            "registered_handlers": list(self.handlers.keys()),
        }