from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass
class NodeContext:
    node_id: str
    role: str
    host: str = "127.0.0.1"
    port: int = 0
    metadata: dict[str, Any] = field(default_factory=dict)

    components: dict[str, Any] = field(default_factory=dict)
    started_at: datetime | None = None
    is_running: bool = False

    def __post_init__(self):
        if not self.node_id:
            raise ValueError("node_id cannot be empty")

        if self.role not in {"master", "worker"}:
            raise ValueError("role must be either 'master' or 'worker'")

    def register_component(self, name: str, component: Any) -> None:
        if not name:
            raise ValueError("Component name cannot be empty")

        self.components[name] = component

    def get_component(self, name: str) -> Any | None:
        return self.components.get(name)

    def remove_component(self, name: str) -> Any | None:
        return self.components.pop(name, None)

    def get_metadata(self) -> dict[str, Any]:
        return {
            **self.metadata,
            "node_id": self.node_id,
            "role": self.role,
            "host": self.host,
            "port": self.port,
        }

    def mark_started(self) -> None:
        self.started_at = datetime.now(timezone.utc)
        self.is_running = True

    def mark_stopped(self) -> None:
        self.is_running = False

    def get_status(self) -> dict[str, Any]:
        return {
            "node_id": self.node_id,
            "role": self.role,
            "host": self.host,
            "port": self.port,
            "is_running": self.is_running,
            "started_at": (
                self.started_at.isoformat()
                if self.started_at
                else None
            ),
            "components": list(self.components.keys()),
        }