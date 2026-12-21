
import pytest

from app.distributed.worker.worker_state import (
    WorkerState,
    WorkerStatus,
)


@pytest.mark.asyncio
async def test_initial_worker_state():
    worker = WorkerState(worker_id="worker-1")

    assert worker.status == WorkerStatus.INITIALIZING


@pytest.mark.asyncio
async def test_worker_busy_and_complete():
    worker = WorkerState(worker_id="worker-1")

    await worker.set_busy()
    assert worker.status == WorkerStatus.BUSY

    await worker.complete_task()
    assert worker.status == WorkerStatus.IDLE


@pytest.mark.asyncio
async def test_worker_unhealthy():
    worker = WorkerState(worker_id="worker-1")

    await worker.mark_unhealthy()

    assert worker.status == WorkerStatus.UNHEALTHY


@pytest.mark.asyncio
async def test_worker_stopped():
    worker = WorkerState(worker_id="worker-1")

    await worker.mark_stopped()

    assert worker.status == WorkerStatus.STOPPED


@pytest.mark.asyncio
async def test_worker_heartbeat():
    worker = WorkerState(worker_id="worker-1")

    await worker.update_heartbeat()

    assert worker.last_heartbeat is not None
