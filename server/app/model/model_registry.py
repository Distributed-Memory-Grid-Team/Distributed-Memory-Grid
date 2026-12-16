import threading
from typing import Any, Dict, Optional


class ModelRegistry:
    """
    Central registry for loaded models and their metadata.
    """

    def __init__(self):
        self.models: Dict[str, Dict[str, Any]] = {}
        self.lock = threading.RLock()

    def register(
        self,
        model_id: str,
        model: Any,
        tokenizer: Any = None,
        config: Any = None,
    ):
        if not model_id:
            raise ValueError("model_id cannot be empty")

        with self.lock:
            self.models[model_id] = {
                "model_id": model_id,
                "model": model,
                "tokenizer": tokenizer,
                "config": config,
                "status": "LOADED",
            }

        return self.get_info(model_id)

    def get(self, model_id: str) -> Optional[Any]:
        with self.lock:
            entry = self.models.get(model_id)

            return entry["model"] if entry else None

    def get_tokenizer(self, model_id: str):
        with self.lock:
            entry = self.models.get(model_id)

            return entry["tokenizer"] if entry else None

    def get_info(self, model_id: str):
        with self.lock:
            entry = self.models.get(model_id)

            if entry is None:
                return None

            return {
                "model_id": entry["model_id"],
                "status": entry["status"],
                "config": (
                    entry["config"].to_dict()
                    if hasattr(entry["config"], "to_dict")
                    else entry["config"]
                ),
            }

    def update_status(self, model_id: str, status: str):
        with self.lock:
            if model_id not in self.models:
                raise KeyError(f"Model '{model_id}' is not registered.")

            self.models[model_id]["status"] = status

    def unregister(self, model_id: str):
        with self.lock:
            return self.models.pop(model_id, None) is not None

    def list_models(self):
        with self.lock:
            return [
                {
                    "model_id": model_id,
                    "status": entry["status"],
                }
                for model_id, entry in self.models.items()
            ]

    def is_loaded(self, model_id: str):
        with self.lock:
            return (
                model_id in self.models
                and self.models[model_id]["status"] == "LOADED"
            )

    def count(self):
        with self.lock:
            return len(self.models)