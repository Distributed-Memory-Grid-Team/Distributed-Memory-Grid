from typing import Any

from fastapi import HTTPException, Request


def get_app_state(request: Request) -> Any:
    """Access shared application state."""
    return request.app.state


def get_inference_engine(request: Request) -> Any:
    """Get the inference engine instance."""

    engine = getattr(request.app.state, "inference_engine", None)

    if engine is None:
        raise HTTPException(
            status_code=503,
            detail="Inference engine is not initialized."
        )

    return engine


def get_master_node(request: Request) -> Any:
    """Get the distributed master node."""

    master = getattr(request.app.state, "master_node", None)

    if master is None:
        raise HTTPException(
            status_code=503,
            detail="Master node is not initialized."
        )

    return master