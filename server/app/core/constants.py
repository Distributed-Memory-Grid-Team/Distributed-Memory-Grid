"""
Shared constants used across the Distributed Memory Grid.
"""

# Application
APP_NAME = "Distributed Memory Grid"
APP_VERSION = "1.0.0"

# API
API_PREFIX = "/api/v1"
HEALTH_ENDPOINT = "/health"

# Node roles
NODE_MASTER = "master"
NODE_WORKER = "worker"

NODE_ROLES = [
    NODE_MASTER,
    NODE_WORKER
]

# Worker states
WORKER_INITIALIZING = "initializing"
WORKER_ACTIVE = "active"
WORKER_BUSY = "busy"
WORKER_UNAVAILABLE = "unavailable"
WORKER_FAILED = "failed"
WORKER_DISCONNECTED = "disconnected"

WORKER_STATES = [
    WORKER_INITIALIZING,
    WORKER_ACTIVE,
    WORKER_BUSY,
    WORKER_UNAVAILABLE,
    WORKER_FAILED,
    WORKER_DISCONNECTED
]

# Task states
TASK_PENDING = "pending"
TASK_RUNNING = "running"
TASK_COMPLETED = "completed"
TASK_FAILED = "failed"
TASK_CANCELLED = "cancelled"

TASK_STATES = [
    TASK_PENDING,
    TASK_RUNNING,
    TASK_COMPLETED,
    TASK_FAILED,
    TASK_CANCELLED
]

# Inference
DEFAULT_MAX_TOKENS = 512
DEFAULT_TEMPERATURE = 0.7
MIN_TEMPERATURE = 0.0
MAX_TEMPERATURE = 2.0

# Distributed communication
DEFAULT_GRPC_MASTER_PORT = 50051
DEFAULT_GRPC_WORKER_PORT = 50052
DEFAULT_HEARTBEAT_INTERVAL = 10
DEFAULT_WORKER_TIMEOUT = 30

# Memory management
DEFAULT_KV_CACHE_SIZE = 4096
DEFAULT_MEMORY_POOL_SIZE = 1024

# WebSocket
WS_CHAT_ENDPOINT = "/ws/v1/chat"
WS_WORKER_ENDPOINT = "/ws/v1/workers"

# Logging
LOG_FORMAT = "%(asctime)s | %(levelname)s | %(name)s | %(message)s"