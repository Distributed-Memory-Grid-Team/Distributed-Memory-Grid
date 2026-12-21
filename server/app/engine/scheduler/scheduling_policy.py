
"""
Distributed worker scheduling policies.

Supports round-robin, least-loaded, resource-aware,
and random worker selection.
"""

import asyncio
import logging
import random

from typing import Any

from app.engine.scheduler.cluster_schema import (
    WorkerNodeInfo,
    WorkerResources,
    TaskRequirements,
    SchedulingStrategy,
    SchedulingDecision,
    NodeStatus,
)

logger = logging.getLogger(__name__)


class SchedulingError(RuntimeError):
    """Raised when no suitable worker can be selected."""


class SchedulingPolicy:
    def __init__(
        self,
        strategy: SchedulingStrategy = SchedulingStrategy.RESOURCE_AWARE,
        cpu_weight: float = 0.25,
        memory_weight: float = 0.30,
        gpu_weight: float = 0.30,
        task_weight: float = 0.15,
    ):
        if not isinstance(strategy, SchedulingStrategy):
            strategy = SchedulingStrategy(strategy)

        weights = [
            cpu_weight,
            memory_weight,
            gpu_weight,
            task_weight,
        ]

        if any(weight < 0 for weight in weights):
            raise ValueError("Scheduling weights cannot be negative")

        if sum(weights) <= 0:
            raise ValueError("At least one weight must be positive")

        self.strategy = strategy

        total_weight = sum(weights)

        self.cpu_weight = cpu_weight / total_weight
        self.memory_weight = memory_weight / total_weight
        self.gpu_weight = gpu_weight / total_weight
        self.task_weight = task_weight / total_weight

        self._round_robin_index = 0
        self._lock = asyncio.Lock()

    async def select_worker(
        self,
        workers: list[WorkerNodeInfo],
        task_id: str,
        requirements: TaskRequirements | None = None,
        strategy: SchedulingStrategy | None = None,
        excluded_workers: set[str] | None = None,
    ) -> SchedulingDecision:
        """
        Select a worker based on the requested strategy.

        Only available workers satisfying the task requirements
        are considered.
        """

        if not task_id:
            raise ValueError("task_id cannot be empty")

        if not isinstance(workers, list):
            raise TypeError("workers must be a list")

        if strategy is None:
            strategy = self.strategy
        elif not isinstance(strategy, SchedulingStrategy):
            strategy = SchedulingStrategy(strategy)

        requirements = requirements or TaskRequirements()
        excluded_workers = excluded_workers or set()

        candidates = self._filter_workers(
            workers,
            requirements,
            excluded_workers,
        )

        if not candidates:
            raise SchedulingError(
                "No available workers satisfy task requirements"
            )

        if strategy == SchedulingStrategy.ROUND_ROBIN:
            selected, score = await self._round_robin(candidates)

        elif strategy == SchedulingStrategy.LEAST_LOADED:
            selected, score = self._least_loaded(candidates)

        elif strategy == SchedulingStrategy.RESOURCE_AWARE:
            selected, score = self._resource_aware(candidates)

        elif strategy == SchedulingStrategy.RANDOM:
            selected = random.choice(candidates)
            score = None

        else:
            raise SchedulingError(
                f"Unsupported scheduling strategy: {strategy}"
            )

        alternatives = [
            worker.worker_id
            for worker in candidates
            if worker.worker_id != selected.worker_id
        ]

        decision = SchedulingDecision(
            task_id=task_id,
            worker_id=selected.worker_id,
            strategy=strategy,
            score=score,
            reason=self._build_reason(selected, strategy),
            alternatives=alternatives,
            success=True,
        )

        logger.info(
            "Task %s assigned to worker %s using %s",
            task_id,
            selected.worker_id,
            strategy.value,
        )

        return decision

    def _filter_workers(
        self,
        workers: list[WorkerNodeInfo],
        requirements: TaskRequirements,
        excluded_workers: set[str],
    ) -> list[WorkerNodeInfo]:
        """Filter unhealthy, unavailable or incompatible workers."""

        candidates = []

        for worker in workers:
            if not isinstance(worker, WorkerNodeInfo):
                raise TypeError(
                    "Every worker must be a WorkerNodeInfo instance"
                )

            if worker.worker_id in excluded_workers:
                continue

            if worker.status != NodeStatus.AVAILABLE:
                continue

            resources = worker.resources

            if resources.available_task_slots <= 0:
                continue

            if resources.cpu_cores < requirements.required_cpu_cores:
                continue

            if (
                resources.memory_available_mb
                < requirements.required_memory_mb
            ):
                continue

            if resources.gpu_count < requirements.required_gpu_count:
                continue

            if (
                resources.gpu_memory_available_mb
                < requirements.required_gpu_memory_mb
            ):
                continue

            if not worker.supports_model(
                requirements.model_name
            ) if requirements.model_name else False:
                continue

            if not all(
                capability in worker.capabilities
                for capability in requirements.required_capabilities
            ):
                continue

            if (
                requirements.preferred_region
                and worker.region != requirements.preferred_region
            ):
                continue

            candidates.append(worker)

        return candidates

    async def _round_robin(
        self,
        workers: list[WorkerNodeInfo],
    ) -> tuple[WorkerNodeInfo, float]:
        """Select workers in rotating order."""

        async with self._lock:
            index = self._round_robin_index % len(workers)

            selected = workers[index]

            self._round_robin_index += 1

            return selected, float(index)

    @staticmethod
    def _least_loaded(
        workers: list[WorkerNodeInfo],
    ) -> tuple[WorkerNodeInfo, float]:
        """Choose the worker with the lowest active task count."""

        selected = min(
            workers,
            key=lambda worker: (
                worker.resources.active_tasks,
                worker.resources.cpu_percent,
                worker.resources.memory_utilization_percent,
                worker.worker_id,
            ),
        )

        return selected, float(
            selected.resources.active_tasks
        )

    def _resource_aware(
        self,
        workers: list[WorkerNodeInfo],
    ) -> tuple[WorkerNodeInfo, float]:
        """
        Score workers using CPU, memory, GPU and task availability.

        Lower score indicates a better candidate.
        """

        scored_workers = []

        for worker in workers:
            resources = worker.resources

            cpu_score = resources.cpu_percent / 100.0

            memory_score = (
                resources.memory_utilization_percent / 100.0
            )

            gpu_score = (
                resources.gpu_utilization_percent / 100.0
                if resources.gpu_count > 0
                else 0.0
            )

            task_score = (
                resources.active_tasks
                / resources.max_concurrent_tasks
            )

            score = (
                self.cpu_weight * cpu_score
                + self.memory_weight * memory_score
                + self.gpu_weight * gpu_score
                + self.task_weight * task_score
            )

            scored_workers.append((score, worker))

        score, selected = min(
            scored_workers,
            key=lambda item: (
                item[0],
                item[1].worker_id,
            ),
        )

        return selected, round(score, 4)

    @staticmethod
    def _build_reason(
        worker: WorkerNodeInfo,
        strategy: SchedulingStrategy,
    ) -> str:
        if strategy == SchedulingStrategy.ROUND_ROBIN:
            return "Selected using round-robin rotation"

        if strategy == SchedulingStrategy.LEAST_LOADED:
            return (
                f"Selected with {worker.resources.active_tasks} "
                "active tasks"
            )

        if strategy == SchedulingStrategy.RESOURCE_AWARE:
            return "Selected based on available resource utilization"

        return "Selected randomly from eligible workers"

    async def select_multiple_workers(
        self,
        workers: list[WorkerNodeInfo],
        task_id: str,
        count: int,
        requirements: TaskRequirements | None = None,
        strategy: SchedulingStrategy | None = None,
    ) -> list[SchedulingDecision]:
        """
        Select multiple distinct workers.

        Useful for distributing model shards or parallel operations.
        """

        if count < 1:
            raise ValueError("count must be at least 1")

        excluded: set[str] = set()
        decisions: list[SchedulingDecision] = []

        for index in range(count):
            decision = await self.select_worker(
                workers=workers,
                task_id=f"{task_id}-shard-{index}",
                requirements=requirements,
                strategy=strategy,
                excluded_workers=excluded,
            )

            excluded.add(decision.worker_id)
            decisions.append(decision)

        return decisions

    def update_strategy(
        self,
        strategy: SchedulingStrategy,
    ) -> None:
        if not isinstance(strategy, SchedulingStrategy):
            strategy = SchedulingStrategy(strategy)

        self.strategy = strategy

    def get_status(self) -> dict[str, Any]:
        return {
            "strategy": self.strategy.value,
            "weights": {
                "cpu": self.cpu_weight,
                "memory": self.memory_weight,
                "gpu": self.gpu_weight,
                "tasks": self.task_weight,
            },
            "round_robin_index": self._round_robin_index,
        }
