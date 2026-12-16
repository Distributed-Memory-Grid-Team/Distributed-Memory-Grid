from datetime import datetime, timezone

from fastapi import APIRouter, Request

router = APIRouter(
    prefix="/api/v1/health",
    tags=["Health"]
)


@router.get("")
async def health_check(request: Request):
    return {
        "success": True,
        "service": "Distributed Memory Grid API",
        "status": "running",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "version": "1.0.0"
    }


@router.get("/ready")
async def readiness_check(request: Request):
    return {
        "success": True,
        "status": "ready",
        "master_initialized": getattr(
            request.app.state, "master_node", None
        ) is not None
    }