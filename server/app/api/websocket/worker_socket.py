import asyncio
import logging
from datetime import datetime, timezone

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

logger = logging.getLogger(__name__)

router = APIRouter()


class WorkerConnectionManager:
    """Manages worker WebSocket connections."""

    def __init__(self):
        self.workers: dict[str, dict] = {}
        self.lock = asyncio.Lock()

    async def connect(
        self,
        websocket: WebSocket,
        worker_id: str
    ):
        await websocket.accept()

        async with self.lock:
            self.workers[worker_id] = {
                "websocket": websocket,
                "worker_id": worker_id,
                "status": "active",
                "connected_at": datetime.now(timezone.utc).isoformat(),
                "last_heartbeat": datetime.now(timezone.utc).isoformat(),
                "cpu_percent": None,
                "memory_percent": None,
            }

    async def disconnect(self, worker_id: str):
        async with self.lock:
            self.workers.pop(worker_id, None)

    async def update_status(self, worker_id: str, data: dict):
        async with self.lock:
            worker = self.workers.get(worker_id)

            if worker is None:
                return

            worker["last_heartbeat"] = datetime.now(
                timezone.utc
            ).isoformat()

            worker["cpu_percent"] = data.get("cpu_percent")
            worker["memory_percent"] = data.get("memory_percent")
            worker["status"] = "active"

    async def get_workers(self):
        async with self.lock:
            return [
                {
                    key: value
                    for key, value in worker.items()
                    if key != "websocket"
                }
                for worker in self.workers.values()
            ]

    async def broadcast(self, message: dict):
        async with self.lock:
            connections = [
                worker["websocket"]
                for worker in self.workers.values()
            ]

        disconnected = []

        for websocket in connections:
            try:
                await websocket.send_json(message)
            except Exception:
                disconnected.append(websocket)

        if disconnected:
            async with self.lock:
                for worker_id, worker in list(self.workers.items()):
                    if worker["websocket"] in disconnected:
                        self.workers.pop(worker_id, None)


worker_manager = WorkerConnectionManager()


@router.websocket("/ws/v1/workers/{worker_id}")
async def worker_websocket(
    websocket: WebSocket,
    worker_id: str
):
    if not worker_id or len(worker_id) > 128:
        await websocket.close(code=1008, reason="Invalid worker ID")
        return

    await worker_manager.connect(websocket, worker_id)

    logger.info("Worker connected: %s", worker_id)

    await worker_manager.broadcast({
        "type": "worker_connected",
        "worker_id": worker_id,
        "timestamp": datetime.now(timezone.utc).isoformat()
    })

    try:
        while True:
            message = await websocket.receive_json()

            if not isinstance(message, dict):
                await websocket.send_json({
                    "type": "error",
                    "message": "Invalid worker message."
                })
                continue

            if message.get("type") == "heartbeat":
                await worker_manager.update_status(
                    worker_id,
                    message
                )

                await websocket.send_json({
                    "type": "heartbeat_ack",
                    "worker_id": worker_id,
                    "timestamp": datetime.now(timezone.utc).isoformat()
                })

            elif message.get("type") == "status":
                await worker_manager.update_status(
                    worker_id,
                    message
                )

            else:
                await websocket.send_json({
                    "type": "error",
                    "message": "Unsupported worker message type."
                })

    except WebSocketDisconnect:
        logger.info("Worker disconnected: %s", worker_id)

    except Exception:
        logger.exception("Worker WebSocket error: %s", worker_id)

    finally:
        await worker_manager.disconnect(worker_id)

        await worker_manager.broadcast({
            "type": "worker_disconnected",
            "worker_id": worker_id,
            "timestamp": datetime.now(timezone.utc).isoformat()
        })