
"""
Distributed Message Handler
Distributed Memory Grid for Real-Time LLM Inference.

Responsibilities:
- Create and validate distributed messages.
- Route messages between Master and Worker nodes.
- Handle asynchronous message processing.
- Support request correlation IDs.
- Handle acknowledgements and timeouts.
- Manage message handlers and callbacks.
"""

import asyncio
import logging
import time
import uuid

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable, Optional

logger = logging.getLogger(__name__)


# ---------------------------------------------------------
# MESSAGE TYPES
# ---------------------------------------------------------

class MessageType(str, Enum):
    REGISTER = "register"
    REGISTER_ACK = "register_ack"

    HEARTBEAT = "heartbeat"
    HEARTBEAT_ACK = "heartbeat_ack"

    TASK_ASSIGN = "task_assign"
    TASK_ACCEPTED = "task_accepted"
    TASK_REJECTED = "task_rejected"
    TASK_RESULT = "task_result"

    INFERENCE_REQUEST = "inference_request"
    INFERENCE_RESPONSE = "inference_response"

    STATUS_UPDATE = "status_update"

    SYNC_REQUEST = "sync_request"
    SYNC_RESPONSE = "sync_response"

    SHUTDOWN = "shutdown"
    SHUTDOWN_ACK = "shutdown_ack"

    ERROR = "error"


class MessagePriority(int, Enum):
    LOW = 1
    NORMAL = 2
    HIGH = 3
    CRITICAL = 4


# ---------------------------------------------------------
# MESSAGE MODEL
# ---------------------------------------------------------

@dataclass
class DistributedMessage:
    message_id: str
    message_type: MessageType

    sender_id: str
    receiver_id: str

    payload: dict[str, Any] = field(default_factory=dict)

    correlation_id: Optional[str] = None

    priority: MessagePriority = MessagePriority.NORMAL

    timestamp: float = field(default_factory=time.time)

    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Convert message into a serializable dictionary."""

        return {
            "message_id": self.message_id,
            "message_type": self.message_type.value,
            "sender_id": self.sender_id,
            "receiver_id": self.receiver_id,
            "payload": self.payload,
            "correlation_id": self.correlation_id,
            "priority": self.priority.value,
            "timestamp": self.timestamp,
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(
        cls,
        data: dict[str, Any],
    ) -> "DistributedMessage":
        """Create a message from a dictionary."""

        if not isinstance(data, dict):
            raise ValueError("Message must be a dictionary.")

        return cls(
            message_id=data["message_id"],
            message_type=MessageType(data["message_type"]),
            sender_id=data["sender_id"],
            receiver_id=data["receiver_id"],
            payload=data.get("payload", {}),
            correlation_id=data.get("correlation_id"),
            priority=MessagePriority(
                data.get("priority", MessagePriority.NORMAL.value)
            ),
            timestamp=data.get("timestamp", time.time()),
            metadata=data.get("metadata", {}),
        )


# ---------------------------------------------------------
# MESSAGE EXCEPTIONS
# ---------------------------------------------------------

class MessageHandlerError(Exception):
    """Base message handling exception."""


class MessageValidationError(MessageHandlerError):
    """Raised when message validation fails."""


class MessageTimeoutError(MessageHandlerError):
    """Raised when message processing times out."""


class MessageRoutingError(MessageHandlerError):
    """Raised when message routing fails."""


# ---------------------------------------------------------
# MESSAGE HANDLER
# ---------------------------------------------------------

class MessageHandler:
    """
    Handles asynchronous distributed message processing.

    This class operates above the gRPC transport layer.
    It does not replace grpc_client.py or grpc_server.py.
    """

    def __init__(
        self,
        node_id: str,
        connection_manager=None,
        default_timeout: float = 30.0,
        max_concurrent_messages: int = 100,
    ) -> None:

        self.node_id = node_id
        self.connection_manager = connection_manager

        self.default_timeout = default_timeout

        self._handlers: dict[
            MessageType,
            Callable,
        ] = {}

        self._pending_requests: dict[
            str,
            asyncio.Future,
        ] = {}

        self._semaphore = asyncio.Semaphore(
            max_concurrent_messages
        )

        self._closed = False

        self._lock = asyncio.Lock()

        self._processed_messages = 0
        self._failed_messages = 0

    # -----------------------------------------------------
    # MESSAGE CREATION
    # -----------------------------------------------------

    def create_message(
        self,
        message_type: MessageType,
        receiver_id: str,
        payload: Optional[dict[str, Any]] = None,
        correlation_id: Optional[str] = None,
        priority: MessagePriority = MessagePriority.NORMAL,
        metadata: Optional[dict[str, Any]] = None,
    ) -> DistributedMessage:

        if not receiver_id:
            raise MessageValidationError(
                "Receiver ID is required."
            )

        if not isinstance(message_type, MessageType):
            raise MessageValidationError(
                "Invalid message type."
            )

        return DistributedMessage(
            message_id=str(uuid.uuid4()),
            message_type=message_type,
            sender_id=self.node_id,
            receiver_id=receiver_id,
            payload=payload or {},
            correlation_id=correlation_id,
            priority=priority,
            metadata=metadata or {},
        )

    # -----------------------------------------------------
    # MESSAGE VALIDATION
    # -----------------------------------------------------

    def validate_message(
        self,
        message: DistributedMessage,
    ) -> None:

        if not isinstance(message, DistributedMessage):
            raise MessageValidationError(
                "Invalid distributed message."
            )

        if not message.message_id:
            raise MessageValidationError(
                "Message ID is required."
            )

        if not message.sender_id or not message.receiver_id:
            raise MessageValidationError(
                "Sender and receiver IDs are required."
            )

        if not isinstance(message.payload, dict):
            raise MessageValidationError(
                "Message payload must be a dictionary."
            )

        if message.receiver_id != self.node_id:
            raise MessageValidationError(
                "Message is addressed to another node."
            )

        if not isinstance(message.timestamp, (int, float)):
            raise MessageValidationError(
                "Invalid message timestamp."
            )

    # -----------------------------------------------------
    # REGISTER MESSAGE HANDLERS
    # -----------------------------------------------------

    def register_handler(
        self,
        message_type: MessageType,
        callback: Callable,
    ) -> None:

        if not callable(callback):
            raise ValueError(
                "Message callback must be callable."
            )

        self._handlers[message_type] = callback

        logger.info(
            "Registered handler for message type: %s",
            message_type.value,
        )

    def unregister_handler(
        self,
        message_type: MessageType,
    ) -> bool:

        return self._handlers.pop(
            message_type,
            None,
        ) is not None

    # -----------------------------------------------------
    # MESSAGE PROCESSING
    # -----------------------------------------------------

    async def process_message(
        self,
        message: DistributedMessage,
    ) -> Any:

        self.validate_message(message)

        if self._closed:
            raise MessageHandlerError(
                "Message handler is closed."
            )

        async with self._semaphore:

            try:

                # Resolve an outstanding request if this is
                # its corresponding response.
                if message.correlation_id:
                    future = self._pending_requests.get(
                        message.correlation_id
                    )

                    if future and not future.done():
                        future.set_result(message)
                        self._processed_messages += 1
                        return message

                callback = self._handlers.get(
                    message.message_type
                )

                if callback is None:
                    raise MessageRoutingError(
                        f"No handler registered for "
                        f"{message.message_type.value}"
                    )

                result = callback(message)

                if asyncio.iscoroutine(result) or asyncio.isfuture(result):
                    result = await result

                self._processed_messages += 1

                logger.debug(
                    "Processed message %s from %s",
                    message.message_id,
                    message.sender_id,
                )

                return result

            except Exception:
                self._failed_messages += 1

                logger.exception(
                    "Failed to process message %s",
                    message.message_id,
                )

                raise

    # -----------------------------------------------------
    # SEND MESSAGE THROUGH GRPC CLIENT
    # -----------------------------------------------------

    async def send_message(
        self,
        message: DistributedMessage,
        timeout: Optional[float] = None,
    ) -> Any:

        self.validate_outgoing_message(message)

        if self._closed:
            raise MessageHandlerError(
                "Message handler is closed."
            )

        if self.connection_manager is None:
            raise MessageRoutingError(
                "Connection manager is not configured."
            )

        channel = await self.connection_manager.get_channel(
            message.receiver_id
        )

        if channel is None:
            raise MessageRoutingError(
                f"No gRPC connection for node "
                f"{message.receiver_id}"
            )

        raise NotImplementedError(
            "Connect send_message to your generated "
            "inference_pb2_grpc service stub. "
            "The transport method depends on your .proto definition."
        )

    def validate_outgoing_message(
        self,
        message: DistributedMessage,
    ) -> None:

        if not isinstance(message, DistributedMessage):
            raise MessageValidationError(
                "Invalid outgoing message."
            )

        if not message.message_id:
            raise MessageValidationError(
                "Message ID is required."
            )

        if message.sender_id != self.node_id:
            raise MessageValidationError(
                "Sender ID does not match the current node."
            )

        if not message.receiver_id:
            raise MessageValidationError(
                "Receiver ID is required."
            )

    # -----------------------------------------------------
    # REQUEST / RESPONSE CORRELATION
    # -----------------------------------------------------

    async def wait_for_response(
        self,
        correlation_id: str,
        timeout: Optional[float] = None,
    ) -> DistributedMessage:

        if not correlation_id:
            raise ValueError(
                "Correlation ID is required."
            )

        future = asyncio.get_running_loop().create_future()

        async with self._lock:

            if correlation_id in self._pending_requests:
                raise ValueError(
                    f"Duplicate correlation ID: {correlation_id}"
                )

            self._pending_requests[correlation_id] = future

        try:

            return await asyncio.wait_for(
                future,
                timeout=timeout or self.default_timeout,
            )

        except asyncio.TimeoutError as exc:

            raise MessageTimeoutError(
                f"Response timeout for {correlation_id}"
            ) from exc

        finally:

            async with self._lock:
                self._pending_requests.pop(
                    correlation_id,
                    None,
                )

    # -----------------------------------------------------
    # MESSAGE ACKNOWLEDGEMENT
    # -----------------------------------------------------

    def create_acknowledgement(
        self,
        original_message: DistributedMessage,
        payload: Optional[dict[str, Any]] = None,
    ) -> DistributedMessage:

        return self.create_message(
            message_type=MessageType.STATUS_UPDATE,
            receiver_id=original_message.sender_id,
            payload={
                "status": "acknowledged",
                "original_message_id": original_message.message_id,
                **(payload or {}),
            },
            correlation_id=original_message.correlation_id,
        )

    # -----------------------------------------------------
    # METRICS
    # -----------------------------------------------------

    def get_statistics(self) -> dict[str, Any]:

        return {
            "node_id": self.node_id,
            "processed_messages": self._processed_messages,
            "failed_messages": self._failed_messages,
            "pending_requests": len(self._pending_requests),
            "registered_handlers": len(self._handlers),
            "closed": self._closed,
        }

    # -----------------------------------------------------
    # LIFECYCLE
    # -----------------------------------------------------

    async def start(self) -> None:

        self._closed = False

        logger.info(
            "Message handler started for node %s",
            self.node_id,
        )

    async def stop(self) -> None:

        self._closed = True

        async with self._lock:

            pending = list(
                self._pending_requests.values()
            )

            self._pending_requests.clear()

            for future in pending:
                if not future.done():
                    future.cancel()

        logger.info(
            "Message handler stopped for node %s",
            self.node_id,
        )
