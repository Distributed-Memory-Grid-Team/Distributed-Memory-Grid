
import pytest

from app.engine.scheduler.cluster_schema import (
    NodeStatus,
    SchedulingStrategy,
    TaskRequirements,
    WorkerNodeInfo,
    WorkerResources,
)
from app.engine.scheduler.scheduling_policy import (
    SchedulingPolicy,
    SchedulingError,
)


def create_worker(worker_id):
    return WorkerNodeInfo(
        worker_id=worker_id,
        host="127.0.0.1",
        port=50051,
        status=NodeStatus.ACTIVE,
        resources=WorkerResources(
            cpu_cores=8,
            available_cpu_cores=4,
            memory_mb=8192,
            available_memory_mb=4096,
        ),
    )


def test_select_worker():
    policy = SchedulingPolicy(
        strategy=SchedulingStrategy.ROUND_ROBIN
    )

    workers = [
        create_worker("worker-1"),
        create_worker("worker-2"),
    ]

    selected = policy.select_worker(
        workers,
        TaskRequirements(),
    )

    assert selected.worker_id in ["worker-1", "worker-2"]


def test_select_worker_empty_cluster():
    policy = SchedulingPolicy(
        strategy=SchedulingStrategy.ROUND_ROBIN
    )

    with pytest.raises(SchedulingError):
        policy.select_worker([], TaskRequirements())


def test_select_multiple_workers():
    policy = SchedulingPolicy(
        strategy=SchedulingStrategy.ROUND_ROBIN
    )

    workers = [
        create_worker("worker-1"),
        create_worker("worker-2"),
        create_worker("worker-3"),
    ]

    selected = policy.select_multiple_workers(
        workers,
        TaskRequirements(),
        count=2,
    )

    assert len(selected) == 2
    assert len({worker.worker_id for worker in selected}) == 2


def test_insufficient_workers():
    policy = SchedulingPolicy(
        strategy=SchedulingStrategy.ROUND_ROBIN
    )

    with pytest.raises(SchedulingError):
        policy.select_multiple_workers(
            [create_worker("worker-1")],
            TaskRequirements(),
            count=2,
        )
