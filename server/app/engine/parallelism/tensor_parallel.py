import torch
import torch.distributed as dist


class TensorParallel:
    """
    Basic tensor-parallel utilities.

    Each participating process handles a slice of a tensor.
    A distributed process group must be initialized before
    using collective operations across multiple processes.
    """

    def __init__(self, world_size: int = 1, rank: int = 0):
        if world_size < 1:
            raise ValueError("world_size must be at least 1")

        if rank < 0 or rank >= world_size:
            raise ValueError("rank must be between 0 and world_size - 1")

        self.world_size = world_size
        self.rank = rank

    def split_tensor(self, tensor: torch.Tensor, dim: int = -1):
        """
        Splits a tensor into equal chunks along the selected dimension.
        """

        dimension_size = tensor.shape[dim]

        if dimension_size % self.world_size != 0:
            raise ValueError(
                f"Dimension size {dimension_size} cannot be evenly "
                f"split across {self.world_size} workers."
            )

        chunks = torch.chunk(tensor, self.world_size, dim=dim)

        return chunks[self.rank].contiguous()

    def all_reduce(self, tensor: torch.Tensor):
        """
        Sums tensors across all ranks when distributed is initialized.
        """

        if self.world_size == 1:
            return tensor

        if not dist.is_available() or not dist.is_initialized():
            raise RuntimeError(
                "PyTorch distributed process group is not initialized."
            )

        dist.all_reduce(tensor, op=dist.ReduceOp.SUM)

        return tensor

    def gather_tensors(self, tensor: torch.Tensor, dim: int = -1):
        """
        Gathers tensor partitions from every process.
        """

        if self.world_size == 1:
            return tensor

        if not dist.is_available() or not dist.is_initialized():
            raise RuntimeError(
                "PyTorch distributed process group is not initialized."
            )

        gathered = [
            torch.empty_like(tensor)
            for _ in range(self.world_size)
        ]

        dist.all_gather(gathered, tensor)

        return torch.cat(gathered, dim=dim)

    def get_parallel_info(self):
        return {
            "world_size": self.world_size,
            "rank": self.rank,
            "distributed": self.world_size > 1,
        }