from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

router = APIRouter(
    prefix="/api/v1/models",
    tags=["Models"]
)


class ModelLoadRequest(BaseModel):
    model_name: str = Field(min_length=1)
    model_path: str | None = None


@router.get("")
async def list_models(request: Request):
    registry = getattr(request.app.state, "model_registry", None)

    if registry is None:
        return {
            "success": True,
            "models": [],
            "message": "Model registry is not initialized."
        }

    if hasattr(registry, "list_models"):
        models = registry.list_models()

        return {
            "success": True,
            "models": models
        }

    return {
        "success": True,
        "models": []
    }


@router.post("/load")
async def load_model(
    payload: ModelLoadRequest,
    request: Request
):
    loader = getattr(request.app.state, "model_loader", None)

    if loader is None:
        raise HTTPException(
            status_code=503,
            detail="Model loader is not initialized."
        )

    if not hasattr(loader, "load_model"):
        raise HTTPException(
            status_code=501,
            detail="Model loading is not implemented."
        )

    result = loader.load_model(
        payload.model_name,
        payload.model_path
    )

    if hasattr(result, "__await__"):
        result = await result

    return {
        "success": True,
        "message": "Model loading requested.",
        "model": payload.model_name,
        "result": result
    }