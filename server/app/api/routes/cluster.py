from fastapi import APIRouter, Request

router = APIRouter(
    prefix="/api/v1/cluster",
    tags=["Cluster"]
)


@router.get("/status")
async def cluster_status(request: Request):
    master = getattr(request.app.state, "master_node", None)

    if master is None:
        return {
            "success": True,
            "status": "not_initialized",
            "total_workers": 0,
            "active_workers": 0
        }

    registry = getattr(master, "worker_registry", None)

    workers = []

    if registry is not None and hasattr(registry, "list_workers"):
        workers = registry.list_workers()

    active_workers = sum(
        1 for worker in workers
        if isinstance(worker, dict)
        and worker.get("status") == "active"
    )

    return {
        "success": True,
        "status": "running",
        "total_workers": len(workers),
        "active_workers": active_workers,
        "workers": workers
    }