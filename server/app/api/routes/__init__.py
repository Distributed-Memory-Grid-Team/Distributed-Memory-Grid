
from fastapi import APIRouter

from app.api.routes.health import router as health_router
from app.api.routes.chat import router as chat_router
from app.api.routes.models import router as models_router
from app.api.routes.workers import router as workers_router
from app.api.routes.cluster import router as cluster_router
from app.api.routes.inference import router as inference_router
from app.api.routes.metrics import router as metrics_router
from app.api.routes.system import router as system_router

router = APIRouter()

router.include_router(health_router)
router.include_router(chat_router)
router.include_router(models_router)
router.include_router(workers_router)
router.include_router(cluster_router)
router.include_router(inference_router)
router.include_router(metrics_router)
router.include_router(system_router)
