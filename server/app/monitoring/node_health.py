import asyncio
import time
from datetime import datetime, timezone
from typing import Any


class NodeHealthMonitor:
    def __init__(
        self,
        heartbeat_timeout: int = 30,
        check_interval: int = 5,
    ):
        self.heartbeat_timeout = heartbeat_timeout
        self.check_interval = check_interval

        self.nodes: dict[str, dict[str, Any]] = {}
        self.lock = asyncio.Lock()

        self._monitor_task = None
        self._running = False

    async def register_node(
        self,
        node_id: str,
        hostname: str = "unknown",
        address: str = "unknown",
        node_type: str = "worker",
    ) -> dict[str, Any]:

        now = time.time()

        async with self.lock:
            node = {
                "node_id": node_id,
                "hostname": hostname,
                "address": address,
                "node_type": node_type,
                "status": "HEALTHY",
                "last_heartbeat": now,
                "registered_at": datetime.now(timezone.utc).isoformat(),
            }

            self.nodes[node_id] = node

            return node.copy()

    async def heartbeat(
        self,
        node_id: str,
        metadata: dict[str, Any] | None = None,
    ) -> bool:

        async with self.lock:
            node = self.nodes.get(node_id)

            if node is None:
                return False

            node["last_heartbeat"] = time.time()
            node["status"] = "HEALTHY"

            if metadata:
                node["metadata"] = metadata

            return True

    async def check_node(self, node_id: str) -> dict[str, Any] | None:
        async with self.lock:
            node = self.nodes.get(node_id)

            if node is None:
                return None

            elapsed = time.time() - node["last_heartbeat"]

            if elapsed > self.heartbeat_timeout:
                node["status"] = "UNHEALTHY"
            else:
                node["status"] = "HEALTHY"

            result = node.copy()
            result["seconds_since_heartbeat"] = round(elapsed, 2)

            return result

    async def check_all_nodes(self) -> list[dict[str, Any]]:
        async with self.lock:
            now = time.time()
            results = []

            for node in self.nodes.values():
                elapsed = now - node["last_heartbeat"]

                node["status"] = (
                    "UNHEALTHY"
                    if elapsed > self.heartbeat_timeout
                    else "HEALTHY"
                )

                result = node.copy()
                result["seconds_since_heartbeat"] = round(elapsed, 2)

                results.append(result)

            return results

    async def remove_node(self, node_id: str) -> bool:
        async with self.lock:
            return self.nodes.pop(node_id, None) is not None

    async def get_cluster_health(self) -> dict[str, Any]:
        nodes = await self.check_all_nodes()

        healthy = sum(
            1 for node in nodes if node["status"] == "HEALTHY"
        )

        unhealthy = len(nodes) - healthy

        return {
            "total_nodes": len(nodes),
            "healthy_nodes": healthy,
            "unhealthy_nodes": unhealthy,
            "cluster_status": (
                "HEALTHY"
                if unhealthy == 0
                else "DEGRADED"
            ),
            "nodes": nodes,
        }

    async def _monitor_loop(self):
        while self._running:
            try:
                await self.check_all_nodes()
            except Exception as exc:
                print(f"Node health monitoring error: {exc}")

            await asyncio.sleep(self.check_interval)

    async def start(self):
        if self._running:
            return

        self._running = True
        self._monitor_task = asyncio.create_task(
            self._monitor_loop()
        )

    async def stop(self):
        self._running = False

        if self._monitor_task:
            self._monitor_task.cancel()

            try:
                await self._monitor_task
            except asyncio.CancelledError:
                pass

            self._monitor_task = None