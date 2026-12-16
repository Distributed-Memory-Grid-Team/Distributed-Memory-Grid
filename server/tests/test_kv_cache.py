import torch

from app.memory.kv_cache import KVCache


def test_kv_cache_store_and_retrieve():
    cache = KVCache()

    key = torch.randn(1, 2, 4, 8)
    value = torch.randn(1, 2, 4, 8)

    cache.put(
        request_id="request-001",
        layer_id=0,
        key=key,
        value=value,
    )

    result = cache.get(
        request_id="request-001",
        layer_id=0,
    )

    assert result is not None

    cached_key, cached_value = result

    assert torch.equal(cached_key, key)
    assert torch.equal(cached_value, value)


def test_kv_cache_missing_request():
    cache = KVCache()

    result = cache.get(
        request_id="missing-request",
        layer_id=0,
    )

    assert result is None


def test_kv_cache_clear_request():
    cache = KVCache()

    key = torch.randn(1, 2, 4, 8)
    value = torch.randn(1, 2, 4, 8)

    cache.put("request-002", 0, key, value)

    cache.clear_request("request-002")

    result = cache.get("request-002", 0)

    assert result is None