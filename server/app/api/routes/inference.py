from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.api.dependencies import get_inference_engine

router = APIRouter(
    prefix="/api/v1/inference",
    tags=["Inference"]
)


class InferenceRequest(BaseModel):
    prompt: str = Field(min_length=1, max_length=10000)
    max_tokens: int = Field(default=100, ge=1, le=2048)


@router.post("/generate")
async def generate_inference(
    payload: InferenceRequest,
    engine=Depends(get_inference_engine)
):
    try:
        result = engine.generate(
            prompt=payload.prompt,
            max_tokens=payload.max_tokens
        )

        if hasattr(result, "__await__"):
            result = await result

        return {
            "success": True,
            "request_id": str(uuid4()),
            "generated_text": result
        }

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Inference failed: {str(exc)}"
        )