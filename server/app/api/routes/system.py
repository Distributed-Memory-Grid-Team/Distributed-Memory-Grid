import platform
from datetime import datetime, timezone

from fastapi import APIRouter, Request

router = APIRouter(
    prefix="/api/v1/system",
    tags=["System"]
)


@router.get("/info")
async def system_info(request: Request):
    return {
        "success": True,
        "application": "Distributed Memory Grid",
        "version": "1.0.0",
        "python_version": platform.python_version(),
        "operating_system": platform.system(),
        "architecture": platform.machine(),
        "timestamp": datetime.now(timezone.utc).isoformat()
    }


@router.get("/status")
async def system_status(request: Request):
    return {
        "success": True,
        "api": "running",
        "master": (
            "initialized"
            if getattr(request.app.state, "master_node", None)
            else "not_initialized"
        ),
        "inference_engine": (
            "initialized"
            if getattr(request.app.state, "inference_engine", None)
            else "not_initialized"
        )
    }