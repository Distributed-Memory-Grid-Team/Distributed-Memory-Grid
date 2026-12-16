from datetime import datetime, timezone

from app.core.logging import logger
from app.core.exceptions import (
    ModelNotFoundException,
    ModelLoadingException,
)
from app.schemas.model_schema import (
    ModelInfo,
    ModelLoadRequest,
    ModelResponse,
)


class ModelService:
    """Manages model registration, loading and unloading."""

    def __init__(self, model_registry=None, model_loader=None):
        self.model_registry = model_registry
        self.model_loader = model_loader
        self.models = {}

    def set_dependencies(self, model_registry=None, model_loader=None):
        if model_registry is not None:
            self.model_registry = model_registry

        if model_loader is not None:
            self.model_loader = model_loader

    async def load_model(
        self,
        request: ModelLoadRequest,
    ) -> ModelResponse:

        model_id = request.model_id

        logger.info("Loading model: %s", model_id)

        try:
            if self.model_loader is None:
                raise ModelLoadingException(
                    "Model loader is not initialized."
                )

            loader = self.model_loader

            if hasattr(loader, "load_model"):
                result = loader.load_model(
                    model_name=request.model_name,
                    model_path=request.model_path,
                    device=request.device,
                    dtype=request.dtype,
                )
            elif callable(loader):
                result = loader(request)
            else:
                raise ModelLoadingException(
                    "Invalid model loader implementation."
                )

            import inspect

            if inspect.isawaitable(result):
                result = await result

            model_info = ModelInfo(
                model_id=model_id,
                model_name=request.model_name,
                model_path=request.model_path,
                status="loaded",
                device=request.device,
                dtype=request.dtype,
                tensor_parallel_size=request.tensor_parallel_size,
                loaded_at=datetime.now(timezone.utc),
            )

            self.models[model_id] = {
                "info": model_info,
                "instance": result,
            }

            if self.model_registry is not None:
                if hasattr(self.model_registry, "register_model"):
                    self.model_registry.register_model(
                        model_id=model_id,
                        model=result,
                    )

            return ModelResponse(
                success=True,
                message=f"Model '{model_id}' loaded successfully.",
                model=model_info,
            )

        except Exception as exc:
            logger.exception("Model loading failed: %s", model_id)

            if isinstance(exc, ModelLoadingException):
                raise

            raise ModelLoadingException(str(exc)) from exc

    def list_models(self) -> list[ModelInfo]:
        """Return registered model information."""

        return [
            item["info"]
            for item in self.models.values()
        ]

    def get_model(self, model_id: str):
        """Get a loaded model instance."""

        if model_id not in self.models:
            raise ModelNotFoundException(model_id)

        return self.models[model_id]["instance"]

    def get_model_info(self, model_id: str) -> ModelInfo:
        if model_id not in self.models:
            raise ModelNotFoundException(model_id)

        return self.models[model_id]["info"]

    async def unload_model(self, model_id: str) -> ModelResponse:
        """Unload a model from local service storage."""

        if model_id not in self.models:
            raise ModelNotFoundException(model_id)

        try:
            if self.model_loader and hasattr(
                self.model_loader, "unload_model"
            ):
                result = self.model_loader.unload_model(model_id)

                import inspect

                if inspect.isawaitable(result):
                    await result

            del self.models[model_id]

            logger.info("Model unloaded: %s", model_id)

            return ModelResponse(
                success=True,
                message=f"Model '{model_id}' unloaded successfully.",
            )

        except Exception as exc:
            logger.exception("Model unloading failed: %s", model_id)
            raise ModelLoadingException(str(exc)) from exc