import logging
from typing import Any

from app.distributed.runtime.cluster_runtime import ClusterRuntime
from app.distributed.runtime.node_context import NodeContext

logger = logging.getLogger(__name__)


class WorkerRuntime(ClusterRuntime):
    def __init__(
        self,
        worker_id: str,
        host: str = "127.0.0.1",
        port: int = 50052,
        metadata: dict | None = None,
        components: list[tuple[str, Any]] | None = None,
    ):
        if not worker_id:
            raise ValueError("worker_id cannot be empty")

        context = NodeContext(
            node_id=worker_id,
            role="worker",
            host=host,
            port=port,
            metadata=metadata or {},
        )

        worker_components = components or []

        super().__init__(
            context=context,
            components=worker_components,
        )

        logger.info("WorkerRuntime initialized: %s", worker_id)

    def get_worker_status(self) -> dict:
        return {
            "worker": self.context.get_status(),
            "runtime": self.get_status(),
        }

    def get_component_status(self, component_name: str) -> dict:
        component = self.context.get_component(component_name)

        if component is None:
            raise KeyError(
                f"Component '{component_name}' is not registered"
            )

        status_method = getattr(component, "get_status", None)

        if not callable(status_method):
            return {
                "component": component_name,
                "status": "status_not_available",
            }

        return {
            "component": component_name,
            "status": status_method(),
        }