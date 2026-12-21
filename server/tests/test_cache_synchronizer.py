
import pytest

from app.memory.cache_synchronizer import (
    CacheSynchronizer,
    CacheOperation,
    CacheUpdate,
)


@pytest.mark.asyncio
async def test_cache_synchronizer_start_stop():
    synchronizer = CacheSynchronizer(node_id="node-1")

    await synchronizer.start()
    await synchronizer.stop()


@pytest.mark.asyncio
async def test_generate_cache_version():
    synchronizer = CacheSynchronizer(node_id="node-1")

    version = synchronizer.next_version("cache-key-1")

    assert version >= 1


@pytest.mark.asyncio
async def test_receive_cache_update():
    synchronizer = CacheSynchronizer(node_id="node-2")

    update = CacheUpdate(
        key="model:layer:1",
        operation=CacheOperation.SET,
        source_node="node-1",
        version=1,
        value={"data": "test"},
    )

    result = await synchronizer.receive_update(update)

    assert result is not False


@pytest.mark.asyncio
async def test_cache_listener_registration():
    synchronizer = CacheSynchronizer(node_id="node-1")

    received = []

    async def listener(update):
        received.append(update)

    synchronizer.register_listener(listener)

    assert listener in synchronizer._listeners

    synchronizer.unregister_listener(listener)

    assert listener not in synchronizer._listeners
