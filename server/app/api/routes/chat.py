from uuid import uuid4

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.api.dependencies import get_inference_engine
from fastapi import Depends

router = APIRouter(
    prefix="/api/v1/chat",
    tags=["Chat"]
)


class ChatRequest(BaseModel):
    prompt: str = Field(min_length=1, max_length=10000)
    model: str = "tinyllama"
    max_tokens: int = Field(default=100, ge=1, le=2048)
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)


@router.post("")
async def create_chat(
    payload: ChatRequest,
    engine=Depends(get_inference_engine)
):
    request_id = str(uuid4())

    try:
        if hasattr(engine, "generate"):
            result = engine.generate(
                prompt=payload.prompt,
                max_tokens=payload.max_tokens,
                temperature=payload.temperature
            )

            if hasattr(result, "__await__"):
                result = await result

            return {
                "success": True,
                "request_id": request_id,
                "model": payload.model,
                "response": result
            }

        raise HTTPException(
            status_code=501,
            detail="Inference generation is not implemented."
        )

    except HTTPException:
        raise

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Chat generation failed: {str(exc)}"
        )