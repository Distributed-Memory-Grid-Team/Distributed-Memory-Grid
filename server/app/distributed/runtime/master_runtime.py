import logging
from typing import Any

from app.distributed.master.cluster_coordinator import ClusterCoordinator
from app.distributed.master.heartbeat_manager import HeartbeatManager
from app.distributed.master.failure_detector import FailureDetector

from app.distributed.runtime.cluster_runtime import ClusterRuntime
from app.distributed.runtime.node_context import NodeContext

logger = logging.getLogger(__name__)


class MasterRuntime(ClusterRuntime):
    def __init__(
        self,
        master_id: str,
        host: str = "127.0.0.1",
        port: int = 50051,
        heartbeat_interval: float = 10.0,
        heartbeat_timeout: float = 30.0,
        failure_check_interval: float = 5.0,
        coordinator: Any | None = None,
        heartbeat_manager: Any | None = None,
        failure_detector: Any | None = None,
    ):
        if not master_id:
            raise ValueError("master_id cannot be empty")

        self.coordinator = coordinator or ClusterCoordinator(
            master_id=master_id
        )

        self.heartbeat_manager = (
            heartbeat_manager
            or HeartbeatManager(
                coordinator=self.coordinator,
                heartbeat_interval=heartbeat_interval,
                heartbeat_timeout=heartbeat_timeout,
            )
        )

        self.failure_detector = (
            failure_detector
            or FailureDetector(
                coordinator=self.coordinator,
                heartbeat_timeout=heartbeat_timeout,
                check_interval=failure_check_interval,
            )
        )

        context = NodeContext(
            node_id=master_id,
            role="master",
            host=host,
            port=port,
            metadata={
                "heartbeat_interval": heartbeat_interval,
                "heartbeat_timeout": heartbeat_timeout,
            },
        )

        components = [
            ("cluster_coordinator", self.coordinator),
            ("heartbeat_manager", self.heartbeat_manager),
            ("failure_detector", self.failure_detector),
        ]

        super().__init__(
            context=context,
            components=components,
        )

        logger.info("MasterRuntime initialized: %s", master_id)

    def get_cluster_status(self) -> dict:
        return {
            "master": self.context.get_status(),
            "runtime": self.get_status(),
            "active_workers": (
                self.coordinator.get_available_worker_count()
            ),
        }

    async def get_active_workers(self):
        return self.coordinator.get_active_workers()