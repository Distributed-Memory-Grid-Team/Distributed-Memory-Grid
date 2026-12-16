from fastapi import APIRouter, Request

router = APIRouter(
    prefix="/api/v1/metrics",
    tags=["Metrics"]
)


@router.get("")
async def get_metrics(request: Request):
    collector = getattr(request.app.state, "metrics_collector", None)

    if collector is None:
        return {
            "success": True,
            "metrics": {
                "ttft_ms": None,
                "tokens_per_second": None,
                "total_requests": 0,
                "active_requests": 0
            },
            "message": "Metrics collector is not initialized."
        }

    if hasattr(collector, "get_metrics"):
        metrics = collector.get_metrics()

        if hasattr(metrics, "__await__"):
            metrics = await metrics

        return {
            "success": True,
            "metrics": metrics
        }

    return {
        "success": True,
        "metrics": {}
    }


@router.get("/system")
async def system_metrics(request: Request):
    collector = getattr(request.app.state, "resource_monitor", None)

    if collector is None:
        return {
            "success": True,
            "cpu_percent": None,
            "memory_percent": None,
            "gpu_memory": None
        }

    if hasattr(collector, "get_metrics"):
        metrics = collector.get_metrics()

        if hasattr(metrics, "__await__"):
            metrics = await metrics

        return {
            "success": True,
            "system_metrics": metrics
        }

    return {
        "success": True,
        "system_metrics": {}
    }