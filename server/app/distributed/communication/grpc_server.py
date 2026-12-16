import asyncio
import json
import time

import grpc

from app.core.config import settings
from app.core.logging import logger

from app.distributed.communication.protocol import (
    inference_pb2,
    inference_pb2_grpc,
)

from app.distributed.communication.grpc_interceptors import (
    GRPCServerAuthInterceptor,
)


class InferenceServiceServicer(
    inference_pb2_grpc.InferenceServiceServicer
):
    """Implements the gRPC inference service."""

    def __init__(
        self,
        worker_node=None,
        master_node=None,
        inference_engine=None,
    ):
        self.worker_node = worker_node
        self.master_node = master_node
        self.inference_engine = inference_engine

    async def RegisterWorker(self, request, context):
        try:
            if self.master_node is None:
                await context.abort(
                    grpc.StatusCode.UNAVAILABLE,
                    "Master node is not initialized.",
                )

            worker_data = {
                "worker_id": request.worker_id,
                "hostname": request.hostname,
                "ip_address": request.ip_address,
                "grpc_port": request.grpc_port,
                "device": request.device,
                "total_memory_mb": request.total_memory_mb,
                "available_memory_mb": request.available_memory_mb,
                "supported_models": list(request.supported_models),
                "status": "active",
            }

            await self.master_node.register_worker(worker_data)

            return inference_pb2.WorkerRegistrationResponse(
                success=True,
                message="Worker registered successfully.",
                worker_id=request.worker_id,
            )

        except Exception as exc:
            logger.exception("Worker registration failed.")

            await context.abort(
                grpc.StatusCode.INTERNAL,
                str(exc),
            )

    async def SendHeartbeat(self, request, context):
        try:
            if self.master_node is None:
                await context.abort(
                    grpc.StatusCode.UNAVAILABLE,
                    "Master node is unavailable.",
                )

            worker = await self.master_node.worker_registry.get_worker(
                request.worker_id
            )

            if worker is None:
                await context.abort(
                    grpc.StatusCode.NOT_FOUND,
                    "Worker is not registered.",
                )

            await self.master_node.worker_registry.update_worker(
                request.worker_id,
                {
                    "status": request.status or "active",
                    "cpu_usage_percent": request.cpu_usage_percent,
                    "memory_usage_percent": request.memory_usage_percent,
                    "available_memory_mb": request.available_memory_mb,
                    "active_tasks": request.active_tasks,
                },
            )

            return inference_pb2.HeartbeatResponse(
                acknowledged=True,
                message="Heartbeat received.",
                server_timestamp=int(time.time()),
            )

        except Exception as exc:
            logger.exception("Heartbeat processing failed.")

            await context.abort(
                grpc.StatusCode.INTERNAL,
                str(exc),
            )

    async def ExecuteTask(self, request, context):
        if self.worker_node is None:
            await context.abort(
                grpc.StatusCode.UNAVAILABLE,
                "This server is not attached to a worker node.",
            )

        if request.worker_id and request.worker_id != self.worker_node.worker_id:
            await context.abort(
                grpc.StatusCode.INVALID_ARGUMENT,
                "Task was sent to the wrong worker.",
            )

        try:
            payload = json.loads(request.payload_json or "{}")

            result = await self.worker_node.execute_task(
                task_id=request.task_id,
                task_type=request.task_type,
                payload=payload,
            )

            return inference_pb2.TaskResponse(
                task_id=request.task_id,
                success=result["status"] == "completed",
                result_json=json.dumps(
                    result.get("result"),
                    default=str,
                ),
                error=result.get("error") or "",
            )

        except json.JSONDecodeError:
            await context.abort(
                grpc.StatusCode.INVALID_ARGUMENT,
                "Invalid task payload JSON.",
            )

        except Exception as exc:
            logger.exception("Task execution failed.")

            await context.abort(
                grpc.StatusCode.INTERNAL,
                str(exc),
            )

    async def StreamTokens(self, request, context):
        if self.inference_engine is None:
            yield inference_pb2.TokenChunk(
                request_id=request.request_id,
                is_final=True,
                error="Inference engine is not initialized.",
            )
            return

        try:
            result = self.inference_engine.generate(
                prompt=request.prompt,
                max_tokens=request.max_tokens,
                temperature=request.temperature,
                model=request.model_id,
            )

            if hasattr(result, "__await__"):
                result = await result

            if hasattr(result, "__aiter__"):
                async for token in result:
                    if not context.is_active():
                        return

                    yield inference_pb2.TokenChunk(
                        request_id=request.request_id,
                        token=str(token),
                    )

            elif hasattr(result, "__iter__") and not isinstance(
                result, (str, bytes, dict)
            ):
                for token in result:
                    if not context.is_active():
                        return

                    yield inference_pb2.TokenChunk(
                        request_id=request.request_id,
                        token=str(token),
                    )

                    await asyncio.sleep(0)

            elif isinstance(result, dict):
                text = (
                    result.get("generated_text")
                    or result.get("response")
                    or result.get("text")
                    or ""
                )

                yield inference_pb2.TokenChunk(
                    request_id=request.request_id,
                    token=text,
                )

            else:
                yield inference_pb2.TokenChunk(
                    request_id=request.request_id,
                    token=str(result),
                )

            yield inference_pb2.TokenChunk(
                request_id=request.request_id,
                is_final=True,
            )

        except asyncio.CancelledError:
            raise

        except Exception as exc:
            logger.exception("Token streaming failed.")

            yield inference_pb2.TokenChunk(
                request_id=request.request_id,
                is_final=True,
                error=str(exc),
            )

    async def CheckHealth(self, request, context):
        node_id = request.node_id or "unknown"

        if self.worker_node is not None:
            status = self.worker_node.status
            healthy = status == "active"
        elif self.master_node is not None:
            status = "active" if self.master_node.initialized else "stopped"
            healthy = self.master_node.initialized
        else:
            status = "uninitialized"
            healthy = False

        return inference_pb2.HealthResponse(
            healthy=healthy,
            node_id=node_id,
            status=status,
            message="Node health check completed.",
        )


class GRPCServer:
    """Starts and stops the asynchronous gRPC server."""

    def __init__(
        self,
        servicer,
        host: str = "0.0.0.0",
        port: int = 50052,
        max_workers: int = 10,
    ):
        self.servicer = servicer
        self.host = host
        self.port = port
        self.max_workers = max_workers
        self.server = None

    async def start(self):
        if self.server is not None:
            return

        self.server = grpc.aio.server(
            interceptors=[
                GRPCServerAuthInterceptor()
            ],
            options=[
                ("grpc.max_send_message_length", 50 * 1024 * 1024),
                ("grpc.max_receive_message_length", 50 * 1024 * 1024),
            ],
        )

        inference_pb2_grpc.add_InferenceServiceServicer_to_server(
            self.servicer,
            self.server,
        )

        address = f"{self.host}:{self.port}"

        self.server.add_insecure_port(address)

        await self.server.start()

        logger.info("gRPC server started at %s", address)

    async def stop(self, grace: float = 5.0):
        if self.server is None:
            return

        await self.server.stop(grace)
        await self.server.wait_for_termination()

        self.server = None

        logger.info("gRPC server stopped.")

    async def wait_for_termination(self):
        if self.server is not None:
            await self.server.wait_for_termination()