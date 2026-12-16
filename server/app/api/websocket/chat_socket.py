import asyncio
import inspect
import json
import logging
from uuid import uuid4

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

logger = logging.getLogger(__name__)

router = APIRouter()


class ChatConnectionManager:
    """Manages active chat WebSocket connections."""

    def __init__(self):
        self.active_connections: dict[str, WebSocket] = {}

    async def connect(self, websocket: WebSocket, connection_id: str):
        await websocket.accept()
        self.active_connections[connection_id] = websocket

    def disconnect(self, connection_id: str):
        self.active_connections.pop(connection_id, None)

    async def send_message(self, connection_id: str, message: dict):
        websocket = self.active_connections.get(connection_id)

        if websocket:
            await websocket.send_json(message)


chat_manager = ChatConnectionManager()


async def stream_generation(engine, payload: dict):
    """
    Generate and stream tokens from the inference engine.

    Supports an async generator or an awaitable returning
    a complete response string.
    """

    result = engine.generate(
        prompt=payload["prompt"],
        max_tokens=payload.get("max_tokens", 100),
        temperature=payload.get("temperature", 0.7),
    )

    if inspect.isawaitable(result):
        result = await result

    if isinstance(result, str):
        yield result
        return

    if isinstance(result, dict):
        text = result.get("generated_text", result.get("text", ""))
        if text:
            yield str(text)
        return

    if hasattr(result, "__aiter__"):
        async for token in result:
            yield token
        return

    if hasattr(result, "__iter__"):
        for token in result:
            yield token
        return

    raise TypeError("Unsupported inference engine output.")


@router.websocket("/ws/v1/chat")
async def chat_websocket(websocket: WebSocket):
    connection_id = str(uuid4())

    await chat_manager.connect(websocket, connection_id)

    logger.info("Chat client connected: %s", connection_id)

    try:
        while True:
            payload = await websocket.receive_json()

            if not isinstance(payload, dict):
                await chat_manager.send_message(
                    connection_id,
                    {"type": "error", "message": "Invalid request format."}
                )
                continue

            prompt = payload.get("prompt")

            if not isinstance(prompt, str) or not prompt.strip():
                await chat_manager.send_message(
                    connection_id,
                    {"type": "error", "message": "Prompt cannot be empty."}
                )
                continue

            max_tokens = payload.get("max_tokens", 100)
            temperature = payload.get("temperature", 0.7)

            if (
                not isinstance(max_tokens, int)
                or isinstance(max_tokens, bool)
                or not 1 <= max_tokens <= 2048
                or not isinstance(temperature, (int, float))
                or isinstance(temperature, bool)
                or not 0 <= temperature <= 2
            ):
                await chat_manager.send_message(
                    connection_id,
                    {"type": "error", "message": "Invalid generation settings."}
                )
                continue

            request_id = str(uuid4())

            engine = getattr(
                websocket.app.state,
                "inference_engine",
                None
            )

            if engine is None:
                await chat_manager.send_message(
                    connection_id,
                    {
                        "type": "error",
                        "request_id": request_id,
                        "message": "Inference engine is not initialized."
                    }
                )
                continue

            await chat_manager.send_message(
                connection_id,
                {
                    "type": "start",
                    "request_id": request_id,
                    "message": "Inference started."
                }
            )

            try:
                async for token in stream_generation(
                    engine,
                    {
                        "prompt": prompt,
                        "max_tokens": max_tokens,
                        "temperature": temperature,
                    }
                ):
                    await chat_manager.send_message(
                        connection_id,
                        {
                            "type": "token",
                            "request_id": request_id,
                            "token": str(token)
                        }
                    )

                await chat_manager.send_message(
                    connection_id,
                    {
                        "type": "complete",
                        "request_id": request_id,
                        "message": "Generation completed."
                    }
                )

            except asyncio.CancelledError:
                raise

            except Exception:
                logger.exception("Inference failed: %s", request_id)

                await chat_manager.send_message(
                    connection_id,
                    {
                        "type": "error",
                        "request_id": request_id,
                        "message": "Inference generation failed."
                    }
                )

    except WebSocketDisconnect:
        logger.info("Chat client disconnected: %s", connection_id)

    except Exception:
        logger.exception("Chat WebSocket error: %s", connection_id)

    finally:
        chat_manager.disconnect(connection_id)