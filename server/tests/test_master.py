import pytest

from app.distributed.master.master_node import MasterNode


@pytest.mark.asyncio
async def test_master_start_and_stop():
    master = MasterNode()

    await master.start()

    await master.stop()


@pytest.mark.asyncio
async def test_master_register_worker():
    master = MasterNode()

    await master.start()

    worker_data = {
        "worker_id": "test-worker-01",
        "hostname": "localhost",
        "ip_address": "127.0.0.1",
        "device": "cpu",
        "supported_models": ["gpt2"],
    }

    result = await master.register_worker(worker_data)

    assert result is not None

    await master.stop()


@pytest.mark.asyncio
async def test_master_cluster_status():
    master = MasterNode()

    await master.start()

    status = await master.get_status()

    assert isinstance(status, dict)

    await master.stop()