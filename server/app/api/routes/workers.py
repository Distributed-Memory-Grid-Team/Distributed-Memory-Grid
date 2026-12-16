from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

router = APIRouter(
    prefix="/api/v1/workers",
    tags=["Workers"]
)


class WorkerRegistration(BaseModel):
    worker_id: str = Field(min_length=1)
    host: str
    port: int = Field(ge=1, le=65535)
    total_memory: float = Field(default=0, ge=0)


@router.get("")
async def list_workers(request: Request):
    master = getattr(request.app.state, "master_node", None)

    if master is None:
        return {
            "success": True,
            "workers": [],
            "message": "Master node is not initialized."
        }

    registry = getattr(master, "worker_registry", None)

    if registry is not None and hasattr(registry, "list_workers"):
        workers = registry.list_workers()

        return {
            "success": True,
            "workers": workers
        }

    return {
        "success": True,
        "workers": []
    }


@router.post("/register")
async def register_worker(
    payload: WorkerRegistration,
    request: Request
):
    master = getattr(request.app.state, "master_node", None)

    if master is None:
        raise HTTPException(
            status_code=503,
            detail="Master node is not initialized."
        )

    registry = getattr(master, "worker_registry", None)

    if registry is None or not hasattr(registry, "register_worker"):
        raise HTTPException(
            status_code=501,
            detail="Worker registration is not implemented."
        )

    result = registry.register_worker(
        worker_id=payload.worker_id,
        host=payload.host,
        port=payload.port,
        total_memory=payload.total_memory
    )

    if hasattr(result, "__await__"):
        result = await result

    return {
        "success": True,
        "message": "Worker registration processed.",
        "worker": payload.model_dump(),
        "result": result
    }