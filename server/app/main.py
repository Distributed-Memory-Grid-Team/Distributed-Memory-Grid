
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
# LOGGING CONFIGURATION
# --------------------------------------------------

logger = logging.getLogger("distributed_memory_grid")

if not logger.handlers:
    logging.basicConfig(
        level=logging.INFO,
        format=(
            "%(asctime)s | %(levelname)s | "
            "%(name)s | %(message)s"
        ),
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
    app.state.is_ready = False
    app.state.is_shutting_down = False

    # Register monitoring services.
    app.state.metrics_collector = metrics_collector
    app.state.performance_monitor = performance_monitor
    app.state.node_health_monitor = node_health_monitor
    app.state.resource_monitor = resource_monitor

    node_monitor_started = False

    try:
        # Start node health monitoring.
        await node_health_monitor.start()
        node_monitor_started = True

        app.state.is_ready = True

        logger.info("Node health monitoring started")
        logger.info("All application services initialized")
        logger.info("Distributed Memory Grid API is ready")

        yield

    except Exception:
        logger.exception(
            "Application lifecycle encountered an error"
        )
        raise

    finally:
        logger.info(
            "Shutting down Distributed Memory Grid API"
        )

        app.state.is_ready = False
        app.state.is_shutting_down = True

        # Stop only services that successfully started.
        if node_monitor_started:
            try:
                await node_health_monitor.stop()
                logger.info(
                    "Node health monitoring stopped"
                )
            except Exception:
                logger.exception(
                    "Failed to stop node health monitoring"
                )

        logger.info(
            "Application shutdown completed"
        )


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

        response.headers["X-Process-Time-Ms"] = str(
            round(elapsed_ms, 3)
        )

        logger.info(
            "%s %s - %s - %.3f ms",
            request.method,
            request.url.path,
            response.status_code,
            elapsed_ms,
        )

        return response

    except Exception:
        elapsed_ms = (
            time.perf_counter() - start_time
        ) * 1000

        logger.exception(
            "Request failed: %s %s - %.3f ms",
            request.method,
            request.url.path,
            elapsed_ms,
        )

        raise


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
        "description": (
            "Real-Time Distributed LLM Inference Platform"
        ),
        "status": "running",
        "documentation": "/docs",
        "health": "/api/v1/health",
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat(),
    }


# --------------------------------------------------
# APPLICATION STATUS
# --------------------------------------------------

@app.get("/api/status", tags=["System"])
async def application_status(request: Request):

    start_time = getattr(
        request.app.state,
        "start_time",
        None,
    )

    uptime = (
        time.time() - start_time
        if start_time is not None
        else 0
    )

    is_ready = getattr(
        request.app.state,
        "is_ready",
        False,
    )

    is_shutting_down = getattr(
        request.app.state,
        "is_shutting_down",
        False,
    )

    return {
        "success": True,
        "application": "Distributed Memory Grid",
        "status": (
            "shutting_down"
            if is_shutting_down
            else "running"
        ),
        "ready": is_ready,
        "uptime_seconds": round(uptime, 2),
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat(),
    }


# --------------------------------------------------
# READINESS ENDPOINT
# --------------------------------------------------

@app.get("/api/ready", tags=["System"])
async def readiness_check(request: Request):

    is_ready = getattr(
        request.app.state,
        "is_ready",
        False,
    )

    if not is_ready:
        return JSONResponse(
            status_code=503,
            content={
                "success": False,
                "ready": False,
                "message": "Application is not ready",
            },
        )

    return {
        "success": True,
        "ready": True,
        "message": "Application is ready",
    }


# --------------------------------------------------
# RESOURCE METRICS
# --------------------------------------------------

@app.get(
    "/api/monitoring/resources",
    tags=["Monitoring"],
)
async def get_resource_metrics():

    return {
        "success": True,
        "data": resource_monitor.get_all_resources(),
    }


# --------------------------------------------------
# SYSTEM METRICS
# --------------------------------------------------

@app.get(
    "/api/monitoring/metrics",
    tags=["Monitoring"],
)
async def get_system_metrics():

    return {
        "success": True,
        "data": metrics_collector.collect_all(),
    }


# --------------------------------------------------
# PERFORMANCE METRICS
# --------------------------------------------------

@app.get(
    "/api/monitoring/performance",
    tags=["Monitoring"],
)
async def get_performance_metrics():

    return {
        "success": True,
        "data": await performance_monitor.get_summary(),
    }


# --------------------------------------------------
# NODE HEALTH METRICS
# --------------------------------------------------

@app.get(
    "/api/monitoring/nodes",
    tags=["Monitoring"],
)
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
        "Application error on %s %s",
        request.method,
        request.url.path,
        exc_info=exc,
    )

    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "message": (
                "An unexpected application error occurred."
            ),
        },
    )
