
"""
Distributed gRPC Connection Manager
Distributed Memory Grid for Real-Time LLM Inference.

Responsibilities:
- Manage asynchronous gRPC channels.
- Maintain reusable node connections.
- Connect master and worker nodes.
- Monitor connection health.
- Handle connection failures.
- Reconnect disconnected nodes.
- Gracefully close connections.
"""

import asyncio
import logging
import time

from dataclasses import dataclass, field
from typing import Optional

import grpc
from grpc import aio

logger = logging.getLogger(__name__)


@dataclass
class NodeConnection:
    """Represents a connection to a distributed node."""

    node_id: str
    address: str
    channel: aio.Channel

    connected: bool = False
    created_at: float = field(default_factory=time.time)
    last_checked: Optional[float] = None
    reconnect_attempts: int = 0

    @property
    def age(self) -> float:
        return time.time() - self.created_at


class ConnectionManager:
    """
    Centralized asynchronous gRPC connection manager.

    Each node receives one reusable gRPC channel.
    """

    def __init__(
        self,
        max_retries: int = 5,
        retry_delay: float = 2.0,
        connection_timeout: float = 10.0,
        keepalive_time_ms: int = 30000,
    ) -> None:

        self.max_retries = max_retries
        self.retry_delay = retry_delay
        self.connection_timeout = connection_timeout
        self.keepalive_time_ms = keepalive_time_ms

        self._connections: dict[str, NodeConnection] = {}

        self._lock = asyncio.Lock()
        self._closed = False

    @property
    def connections(self) -> dict[str, NodeConnection]:
        return self._connections.copy()

    def _create_channel(self, address: str) -> aio.Channel:
        """
        Create an asynchronous gRPC channel.
        """

        options = [
            ("grpc.keepalive_time_ms", self.keepalive_time_ms),
            ("grpc.keepalive_timeout_ms", 10000),
            ("grpc.keepalive_permit_without_calls", 1),
            ("grpc.max_send_message_length", 50 * 1024 * 1024),
            ("grpc.max_receive_message_length", 50 * 1024 * 1024),
        ]

        return aio.insecure_channel(
            address,
            options=options,
        )

    async def connect(
        self,
        node_id: str,
        address: str,
    ) -> NodeConnection:
        """
        Establish or reuse a connection to a node.
        """

        if not node_id or not address:
            raise ValueError(
                "Node ID and address are required."
            )

        if self._closed:
            raise RuntimeError(
                "Connection manager is closed."
            )

        async with self._lock:

            existing = self._connections.get(node_id)

            if existing and existing.address == address:
                if existing.connected:
                    return existing

                await existing.channel.close()

            elif existing:
                await existing.channel.close()

            channel = self._create_channel(address)

            connection = NodeConnection(
                node_id=node_id,
                address=address,
                channel=channel,
            )

            try:
                await asyncio.wait_for(
                    channel.channel_ready(),
                    timeout=self.connection_timeout,
                )

                connection.connected = True
                connection.last_checked = time.time()

                self._connections[node_id] = connection

                logger.info(
                    "Connected to node %s at %s",
                    node_id,
                    address,
                )

                return connection

            except Exception as exc:
                await channel.close()

                logger.error(
                    "Connection failed for node %s: %s",
                    node_id,
                    exc,
                )

                raise ConnectionError(
                    f"Unable to connect to node {node_id} "
                    f"at {address}"
                ) from exc

    async def get_connection(
        self,
        node_id: str,
    ) -> Optional[NodeConnection]:
        """
        Retrieve an existing node connection.
        """

        connection = self._connections.get(node_id)

        if connection is None:
            return None

        return connection

    async def get_channel(
        self,
        node_id: str,
    ) -> Optional[aio.Channel]:
        """
        Retrieve the reusable gRPC channel.
        """

        connection = await self.get_connection(node_id)

        if connection is None:
            return None

        return connection.channel

    async def is_connected(
        self,
        node_id: str,
    ) -> bool:
        """
        Check the current gRPC channel connectivity state.
        """

        connection = self._connections.get(node_id)

        if connection is None:
            return False

        state = connection.channel.get_state(
            try_to_connect=False
        )

        connection.last_checked = time.time()

        connection.connected = (
            state == grpc.ChannelConnectivity.READY
        )

        return connection.connected

    async def wait_until_ready(
        self,
        node_id: str,
        timeout: Optional[float] = None,
    ) -> bool:
        """
        Wait until an existing node channel becomes ready.
        """

        connection = self._connections.get(node_id)

        if connection is None:
            return False

        try:
            await asyncio.wait_for(
                connection.channel.channel_ready(),
                timeout=timeout or self.connection_timeout,
            )

            connection.connected = True
            connection.last_checked = time.time()

            return True

        except asyncio.TimeoutError:
            connection.connected = False

            logger.warning(
                "Node %s did not become ready.",
                node_id,
            )

            return False

    async def reconnect(
        self,
        node_id: str,
    ) -> Optional[NodeConnection]:
        """
        Re-establish a disconnected node connection.
        """

        connection = self._connections.get(node_id)

        if connection is None:
            raise ValueError(
                f"Unknown node: {node_id}"
            )

        address = connection.address

        async with self._lock:
            old_connection = self._connections.pop(
                node_id,
                None,
            )

            if old_connection:
                await old_connection.channel.close()

        for attempt in range(1, self.max_retries + 1):

            if self._closed:
                return None

            try:
                new_connection = await self.connect(
                    node_id=node_id,
                    address=address,
                )

                new_connection.reconnect_attempts = attempt

                logger.info(
                    "Reconnected node %s on attempt %s",
                    node_id,
                    attempt,
                )

                return new_connection

            except (ConnectionError, RuntimeError) as exc:

                logger.warning(
                    "Reconnect attempt %s/%s failed for %s: %s",
                    attempt,
                    self.max_retries,
                    node_id,
                    exc,
                )

                if attempt < self.max_retries:
                    await asyncio.sleep(
                        self.retry_delay * attempt
                    )

        logger.error(
            "Unable to reconnect node %s after %s attempts.",
            node_id,
            self.max_retries,
        )

        return None

    async def disconnect(
        self,
        node_id: str,
    ) -> bool:
        """
        Close and remove a specific node connection.
        """

        async with self._lock:

            connection = self._connections.pop(
                node_id,
                None,
            )

            if connection is None:
                return False

            connection.connected = False

            await connection.channel.close()

            logger.info(
                "Disconnected node %s",
                node_id,
            )

            return True

    async def get_all_connections(self) -> list[dict]:
        """
        Return connection information for all nodes.
        """

        result = []

        for node_id, connection in self._connections.items():

            connected = await self.is_connected(node_id)

            result.append({
                "node_id": node_id,
                "address": connection.address,
                "connected": connected,
                "age_seconds": round(connection.age, 2),
                "last_checked": connection.last_checked,
                "reconnect_attempts": (
                    connection.reconnect_attempts
                ),
            })

        return result

    async def close_all(self) -> None:
        """
        Gracefully close every gRPC connection.
        """

        if self._closed:
            return

        self._closed = True

        async with self._lock:

            connections = list(
                self._connections.values()
            )

            self._connections.clear()

            await asyncio.gather(
                *[
                    connection.channel.close()
                    for connection in connections
                ],
                return_exceptions=True,
            )

        logger.info(
            "All distributed gRPC connections closed."
        )

    async def start(self) -> None:
        """
        Lifecycle-compatible startup.
        """

        self._closed = False

        logger.info(
            "Connection manager initialized."
        )

    async def stop(self) -> None:
        """
        Lifecycle-compatible shutdown.
        """

        await self.close_all()
