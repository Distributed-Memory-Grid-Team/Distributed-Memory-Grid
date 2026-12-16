import pytest

from app.distributed.master.master_node import MasterNode
from app.distributed.worker.worker_node import WorkerNode


@pytest.mark.asyncio
async def test_worker_start_and_stop():
    master = MasterNode()
    await master.start()

    worker = WorkerNode(
        worker_id="test-worker-02",
        master_node=master,
        hostname="localhost",
        ip_address="127.0.0.1",
    )

    await worker.start()

    await worker.stop()
    await master.stop()


@pytest.mark.asyncio
async def test_worker_registration():
    master = MasterNode()
    await master.start()

    worker = WorkerNode(
        worker_id="test-worker-03",
        master_node=master,
        hostname="localhost",
        ip_address="127.0.0.1",
    )

    await worker.start()

    workers = await master.list_workers()

    assert isinstance(workers, (list, dict))

    await worker.stop()
    await master.stop()


@pytest.mark.asyncio
async def test_worker_executor_echo():
    from app.distributed.worker.worker_executor import WorkerExecutor

    executor = WorkerExecutor()

    result = await executor.execute({
        "task_id": "test-task-01",
        "task_type": "echo",
        "payload": {"message": "Hello worker"},
    })

    assert result is not None