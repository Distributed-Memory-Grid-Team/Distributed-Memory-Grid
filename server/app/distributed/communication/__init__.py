"""
gRPC communication package.

Provides asynchronous communication between master
and worker nodes in the Distributed Memory Grid.
"""

from app.distributed.communication.grpc_client import GRPCClient
from app.distributed.communication.grpc_server import GRPCServer

__all__ = [
    "GRPCClient",
    "GRPCServer",
]