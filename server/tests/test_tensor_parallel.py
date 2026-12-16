import pytest
import torch

from app.utils.tensor_utils import TensorUtils


def test_tensor_split_into_shards():
    tensor = torch.arange(12).reshape(6, 2)

    shards = TensorUtils.split_tensor(
        tensor,
        num_shards=3,
        dim=0,
    )

    assert len(shards) == 3
    assert all(shard.shape[0] == 2 for shard in shards)


def test_tensor_merge_restores_original():
    tensor = torch.arange(12).reshape(6, 2)

    shards = TensorUtils.split_tensor(
        tensor,
        num_shards=3,
        dim=0,
    )

    merged = TensorUtils.merge_tensors(shards, dim=0)

    assert torch.equal(merged, tensor)


def test_tensor_split_invalid_shard_count():
    tensor = torch.arange(10)

    with pytest.raises(ValueError):
        TensorUtils.split_tensor(tensor, num_shards=0)


def test_tensor_information():
    tensor = torch.tensor([1.0, 2.0, 3.0])

    info = TensorUtils.get_tensor_info(tensor)

    assert info["shape"] == [3]
    assert info["num_elements"] == 3
    assert info["device"] == "cpu"


def test_tensor_device_transfer():
    tensor = torch.tensor([1, 2, 3])

    result = TensorUtils.move_to_device(tensor, "cpu")

    assert result.device.type == "cpu"