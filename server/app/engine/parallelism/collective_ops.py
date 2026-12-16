import torch
import torch.distributed as dist


class CollectiveOps:
    """
    Wrapper around PyTorch distributed collective operations.
    """

    @staticmethod
    def is_initialized():
        return (
            dist.is_available()
            and dist.is_initialized()
        )

    @staticmethod
    def world_size():
        if not CollectiveOps.is_initialized():
            return 1

        return dist.get_world_size()

    @staticmethod
    def rank():
        if not CollectiveOps.is_initialized():
            return 0

        return dist.get_rank()

    @staticmethod
    def all_reduce(tensor: torch.Tensor, average: bool = False):
        if not CollectiveOps.is_initialized():
            return tensor

        dist.all_reduce(
            tensor,
            op=dist.ReduceOp.SUM,
        )

        if average:
            tensor /= dist.get_world_size()

        return tensor

    @staticmethod
    def broadcast(tensor: torch.Tensor, source_rank: int = 0):
        if not CollectiveOps.is_initialized():
            return tensor

        dist.broadcast(
            tensor,
            src=source_rank,
        )

        return tensor

    @staticmethod
    def barrier():
        if CollectiveOps.is_initialized():
            dist.barrier()

    @staticmethod
    def shutdown():
        if CollectiveOps.is_initialized():
            dist.destroy_process_group()