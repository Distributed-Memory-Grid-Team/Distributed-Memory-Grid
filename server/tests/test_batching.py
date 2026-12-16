import asyncio

import pytest

from app.engine.scheduler.request_queue import RequestQueue
from app.engine.scheduler.batch_manager import BatchManager


@pytest.mark.asyncio
async def test_request_queue_add_and_get():
    queue = RequestQueue()

    request = {
        "request_id": "request-001",
        "prompt": "Hello",
        "model_id": "gpt2",
    }

    await queue.put(request)

    result = await queue.get()

    assert result["request_id"] == "request-001"


@pytest.mark.asyncio
async def test_batch_manager_collects_requests():
    queue = RequestQueue()

    batch_manager = BatchManager(
        request_queue=queue,
        max_batch_size=2,
        max_wait_time=0.1,
    )

    await queue.put({
        "request_id": "request-001",
        "prompt": "First request",
    })

    await queue.put({
        "request_id": "request-002",
        "prompt": "Second request",
    })

    batch = await batch_manager.get_batch()

    assert len(batch) == 2


@pytest.mark.asyncio
async def test_batch_manager_handles_empty_queue():
    queue = RequestQueue()

    batch_manager = BatchManager(
        request_queue=queue,
        max_batch_size=2,
        max_wait_time=0.05,
    )

    batch = await batch_manager.get_batch()

    assert isinstance(batch, list)
    assert len(batch) == 0