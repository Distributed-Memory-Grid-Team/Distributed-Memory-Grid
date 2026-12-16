from contextlib import asynccontextmanager
from datetime import datetime, timezone
import logging
import time

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.api.routes import router as api_router
from app.api.websocket import (
    chat_socket_router,
    worker_socket_router,
)
from app.monitoring import (
    MetricsCollector,
    PerformanceMonitor,
    NodeHealthMonitor,
    ResourceMonitor,
)


# --------------------------------------------------
# LOGGING
# --------------------------------------------------

logger = logging.getLogger("distributed_memory_grid")

if not logger.handlers:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )


# --------------------------------------------------
# MONITORING INSTANCES
# --------------------------------------------------

metrics_collector = MetricsCollector()
performance_monitor = PerformanceMonitor()
node_health_monitor = NodeHealthMonitor()
resource_monitor = ResourceMonitor()


# --------------------------------------------------
# APPLICATION LIFECYCLE
# --------------------------------------------------

@asynccontextmanager
async def lifespan(app: FastAPI):

    logger.info("Starting Distributed Memory Grid API")

    app.state.start_time = time.time()

    app.state.metrics_collector = metrics_collector
    app.state.performance_monitor = performance_monitor
    app.state.node_health_monitor = node_health_monitor
    app.state.resource_monitor = resource_monitor

    # Start background node health monitoring.
    await node_health_monitor.start()

    logger.info("Monitoring services initialized")
    logger.info("Distributed Memory Grid API started")

    yield

    logger.info("Shutting down Distributed Memory Grid API")

    await node_health_monitor.stop()

    logger.info("Application shutdown completed")


# --------------------------------------------------
# FASTAPI APPLICATION
# --------------------------------------------------

app = FastAPI(
    title=getattr(
        settings,
        "APP_NAME",
        "Distributed Memory Grid",
    ),
    description=(
        "Distributed Memory Grid for Real-Time "
        "LLM Inference using Python, FastAPI, "
        "PyTorch, gRPC and distributed workers."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan,
)


# --------------------------------------------------
# CORS MIDDLEWARE
# --------------------------------------------------

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --------------------------------------------------
# REQUEST TIMING MIDDLEWARE
# --------------------------------------------------

@app.middleware("http")
async def request_timing_middleware(
    request: Request,
    call_next,
):
    start_time = time.perf_counter()

    try:
        response = await call_next(request)

        elapsed_ms = (
            time.perf_counter() - start_time
        ) * 1000

        response.headers["X-Process-Time-Ms"] = (
            str(round(elapsed_ms, 3))
        )

        return response

    except Exception:
        logger.exception(
            "Unhandled request error: %s %s",
            request.method,
            request.url.path,
        )

        return JSONResponse(
            status_code=500,
            content={
                "success": False,
                "message": "Internal server error",
            },
        )


# --------------------------------------------------
# API ROUTES
# --------------------------------------------------

app.include_router(
    api_router,
    prefix=getattr(
        settings,
        "API_V1_PREFIX",
        "/api/v1",
    ),
)

# --------------------------------------------------
# WEBSOCKET ROUTES
# --------------------------------------------------

app.include_router(chat_socket_router)
app.include_router(worker_socket_router)


# --------------------------------------------------
# ROOT ENDPOINT
# --------------------------------------------------

@app.get("/", tags=["Root"])
async def root():

    return {
        "success": True,
        "application": "Distributed Memory Grid",
        "version": "1.0.0",
        "description": "Real-Time Distributed LLM Inference Platform",
        "status": "running",
        "documentation": "/docs",
        "health": "/api/v1/health",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


# --------------------------------------------------
# APPLICATION STATUS
# --------------------------------------------------

@app.get("/api/status", tags=["System"])
async def application_status(request: Request):

    uptime = time.time() - request.app.state.start_time

    return {
        "success": True,
        "application": "Distributed Memory Grid",
        "status": "running",
        "uptime_seconds": round(uptime, 2),
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


# --------------------------------------------------
# RESOURCE METRICS
# --------------------------------------------------

@app.get("/api/monitoring/resources", tags=["Monitoring"])
async def get_resource_metrics():

    return {
        "success": True,
        "data": resource_monitor.get_all_resources(),
    }


@app.get("/api/monitoring/metrics", tags=["Monitoring"])
async def get_system_metrics():

    return {
        "success": True,
        "data": metrics_collector.collect_all(),
    }


@app.get("/api/monitoring/performance", tags=["Monitoring"])
async def get_performance_metrics():

    return {
        "success": True,
        "data": await performance_monitor.get_summary(),
    }


@app.get("/api/monitoring/nodes", tags=["Monitoring"])
async def get_node_health():

    return {
        "success": True,
        "data": await node_health_monitor.get_cluster_health(),
    }


# --------------------------------------------------
# GLOBAL EXCEPTION HANDLER
# --------------------------------------------------

@app.exception_handler(Exception)
async def global_exception_handler(
    request: Request,
    exc: Exception,
):

    logger.exception(
        "Application error on %s",
        request.url.path,
    )

    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "message": "An unexpected application error occurred.",
        },
    )