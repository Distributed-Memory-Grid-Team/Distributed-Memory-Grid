import torch


class AttentionParallel:
    """
    Basic attention-related tensor partitioning utilities.

    These methods prepare attention tensors for partitioning.
    They are not a complete distributed attention implementation.
    """

    def __init__(self, world_size: int = 1, rank: int = 0):
        if world_size < 1:
            raise ValueError("world_size must be at least 1")

        if rank < 0 or rank >= world_size:
            raise ValueError("Invalid rank")

        self.world_size = world_size
        self.rank = rank

    def split_heads(self, tensor: torch.Tensor):
        """
        Splits attention heads across workers.

        Expected input shape:
            [batch, sequence_length, num_heads, head_dimension]
        """

        if tensor.ndim != 4:
            raise ValueError(
                "Expected a 4-dimensional attention tensor."
            )

        num_heads = tensor.shape[2]

        if num_heads % self.world_size != 0:
            raise ValueError(
                "Number of attention heads must be divisible "
                "by world_size."
            )

        head_chunks = torch.chunk(
            tensor,
            self.world_size,
            dim=2,
        )

        return head_chunks[self.rank].contiguous()

    def split_sequence(self, tensor: torch.Tensor):
        """
        Splits sequence positions across workers.

        Expected sequence dimension: 1
        """

        if tensor.ndim < 2:
            raise ValueError("Tensor must have a sequence dimension.")

        sequence_length = tensor.shape[1]

        if sequence_length % self.world_size != 0:
            raise ValueError(
                "Sequence length must be divisible by world_size."
            )

        chunks = torch.chunk(
            tensor,
            self.world_size,
            dim=1,
        )

        return chunks[self.rank].contiguous()

    @staticmethod
    def scaled_dot_product_attention(query, key, value, mask=None):
        """
        Computes scaled dot-product attention for local tensors.
        """

        if query.shape[-1] != key.shape[-1]:
            raise ValueError("Query and key dimensions do not match.")

        scale = query.shape[-1] ** -0.5

        scores = torch.matmul(
            query,
            key.transpose(-2, -1),
        ) * scale

        if mask is not None:
            scores = scores.masked_fill(
                mask == 0,
                float("-inf"),
            )

        probabilities = torch.softmax(scores, dim=-1)

        return torch.matmul(probabilities, value)