import grpc

from app.core.config import settings
from app.core.logging import logger


def _get_api_key():
    return getattr(settings, "GRPC_API_KEY", "")


class GRPCServerAuthInterceptor(grpc.aio.ServerInterceptor):
    """
    Validates an optional API key on incoming gRPC requests.

    If GRPC_API_KEY is empty, authentication is disabled.
    Configure a strong key when deploying across machines.
    """

    async def intercept_service(
        self,
        continuation,
        handler_call_details,
    ):
        expected_key = _get_api_key()

        if not expected_key:
            return await continuation(handler_call_details)

        metadata = dict(handler_call_details.invocation_metadata or ())
        supplied_key = metadata.get("x-api-key")

        if supplied_key != expected_key:
            logger.warning(
                "Rejected unauthenticated gRPC request: %s",
                handler_call_details.method,
            )

            async def reject(request, context):
                await context.abort(
                    grpc.StatusCode.UNAUTHENTICATED,
                    "Invalid or missing gRPC API key.",
                )

            original_handler = await continuation(handler_call_details)

            if original_handler is None:
                return None

            if original_handler.unary_unary:
                return grpc.unary_unary_rpc_method_handler(
                    reject,
                    request_deserializer=original_handler.request_deserializer,
                    response_serializer=original_handler.response_serializer,
                )

            if original_handler.unary_stream:
                async def reject_stream(request, context):
                    await context.abort(
                        grpc.StatusCode.UNAUTHENTICATED,
                        "Invalid or missing gRPC API key.",
                    )
                    if False:
                        yield None

                return grpc.unary_stream_rpc_method_handler(
                    reject_stream,
                    request_deserializer=original_handler.request_deserializer,
                    response_serializer=original_handler.response_serializer,
                )

            return original_handler

        return await continuation(handler_call_details)


class GRPCClientMetadataInterceptor(
    grpc.aio.UnaryUnaryClientInterceptor,
    grpc.aio.UnaryStreamClientInterceptor,
):
    """
    Adds API key and node identification metadata
    to outgoing gRPC requests.
    """

    def __init__(self, node_id: str = "distributed-memory-grid"):
        self.node_id = node_id
        self.api_key = _get_api_key()

    def _metadata(self, existing_metadata):
        metadata = list(existing_metadata or ())

        metadata.append(("x-node-id", self.node_id))

        if self.api_key:
            metadata.append(("x-api-key", self.api_key))

        return tuple(metadata)

    async def intercept_unary_unary(
        self,
        continuation,
        client_call_details,
        request,
    ):
        new_details = client_call_details._replace(
            metadata=self._metadata(client_call_details.metadata)
        )

        return await continuation(new_details, request)

    async def intercept_unary_stream(
        self,
        continuation,
        client_call_details,
        request,
    ):
        new_details = client_call_details._replace(
            metadata=self._metadata(client_call_details.metadata)
        )

        return await continuation(new_details, request)