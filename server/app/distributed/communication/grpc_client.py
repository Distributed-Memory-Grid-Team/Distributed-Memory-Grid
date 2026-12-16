import json
import uuid

import grpc

from app.core.config import settings
from app.core.logging import logger

from app.distributed.communication.protocol import (
    inference_pb2,
    inference_pb2_grpc,
)

from app.distributed.communication.grpc_interceptors import (
    GRPCClientMetadataInterceptor,
)


class GRPCClient:
    """Asynchronous gRPC client for distributed node communication."""

    def __init__(
        self,
        target: str | None = None,
        node_id: str = "distributed-memory-grid-client",
        secure: bool = False,
    ):
        self.target = target or (
            f"{settings.MASTER_HOST}:{settings.MASTER_PORT}"
        )

        self.node_id = node_id
        self.secure = secure

        self.channel = None
        self.stub = None

    async def connect(self):
        """Establish connection to the remote gRPC server."""

        if self.channel is not None:
            return

        interceptor = GRPCClientMetadataInterceptor(
            node_id=self.node_id
        )

        if self.secure:
            credentials = grpc.ssl_channel_credentials()

            self.channel = grpc.aio.secure_channel(
                self.target,
                credentials,
                interceptors=[interceptor],
            )
        else:
            self.channel = grpc.aio.insecure_channel(
                self.target,
                interceptors=[interceptor],
            )

        self.stub = inference_pb2_grpc.InferenceServiceStub(
            self.channel
        )

        await self.channel.channel_ready()

        logger.info("Connected to gRPC server: %s", self.target)

    async def close(self):
        """Close the gRPC connection."""

        if self.channel is not None:
            await self.channel.close()

            self.channel = None
            self.stub = None

            logger.info("Disconnected from gRPC server.")

    def _require_connection(self):
        if self.stub is None:
            raise RuntimeError(
                "gRPC client is not connected. Call connect() first."
            )

    async def register_worker(self, worker_data: dict):
        self._require_connection()

        request = inference_pb2.WorkerRegistrationRequest(
            worker_id=worker_data["worker_id"],
            hostname=worker_data.get("hostname", "localhost"),
            ip_address=worker_data.get("ip_address", "127.0.0.1"),
            grpc_port=worker_data.get("grpc_port", 50052),
            device=worker_data.get("device", "cpu"),
            total_memory_mb=worker_data.get("total_memory_mb", 0.0),
            available_memory_mb=worker_data.get(
                "available_memory_mb", 0.0
            ),
            supported_models=worker_data.get(
                "supported_models", []
            ),
        )

        return await self.stub.RegisterWorker(
            request,
            timeout=10,
        )

    async def send_heartbeat(
        self,
        worker_id: str,
        metrics: dict,
    ):
        self._require_connection()

        request = inference_pb2.HeartbeatRequest(
            worker_id=worker_id,
            status=metrics.get("status", "active"),
            cpu_usage_percent=metrics.get(
                "cpu_usage_percent", 0.0
            ),
            memory_usage_percent=metrics.get(
                "memory_usage_percent", 0.0
            ),
            available_memory_mb=metrics.get(
                "available_memory_mb", 0.0
            ),
            active_tasks=metrics.get("active_tasks", 0),
        )

        return await self.stub.SendHeartbeat(
            request,
            timeout=10,
        )

    async def execute_task(
        self,
        task_id: str,
        task_type: str,
        payload: dict,
        worker_id: str = "",
    ):
        self._require_connection()

        request = inference_pb2.TaskRequest(
            task_id=task_id,
            task_type=task_type,
            worker_id=worker_id,
            payload_json=json.dumps(payload),
        )

        response = await self.stub.ExecuteTask(
            request,
            timeout=300,
        )

        try:
            result = json.loads(response.result_json or "null")
        except json.JSONDecodeError:
            result = response.result_json

        return {
            "task_id": response.task_id,
            "success": response.success,
            "result": result,
            "error": response.error,
            "execution_time_ms": response.execution_time_ms,
        }

    async def stream_tokens(
        self,
        prompt: str,
        model_id: str = "gpt2",
        max_tokens: int = 512,
        temperature: float = 0.7,
        request_id: str | None = None,
    ):
        """Receive generated token chunks asynchronously."""

        self._require_connection()

        request = inference_pb2.TokenRequest(
            request_id=request_id or str(uuid.uuid4()),
            prompt=prompt,
            model_id=model_id,
            max_tokens=max_tokens,
            temperature=temperature,
        )

        async for chunk in self.stub.StreamTokens(
            request,
            timeout=300,
        ):
            if chunk.error:
                raise RuntimeError(chunk.error)

            if chunk.token:
                yield chunk.token

            if chunk.is_final:
                break

    async def check_health(self):
        self._require_connection()

        request = inference_pb2.HealthRequest(
            node_id=self.node_id
        )

        response = await self.stub.CheckHealth(
            request,
            timeout=10,
        )

        return {
            "healthy": response.healthy,
            "node_id": response.node_id,
            "status": response.status,
            "message": response.message,
        }

    async def wait_until_ready(self):
        """Wait until the remote server becomes available."""

        if self.channel is None:
            await self.connect()
        else:
            await self.channel.channel_ready()

        return True

    async def __aenter__(self):
        await self.connect()
        return self

    async def __aexit__(self, exc_type, exc_value, traceback):
        await self.close()