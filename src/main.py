"""FastAPI backend service for ETL pipeline with clean architecture."""
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import logging
import time
import uuid
from datetime import datetime
from typing import Dict, Any

from src.config import get_settings
from src.api.dependencies import get_db_manager, close_db_manager
from src.api import data, health, stats

logger = logging.getLogger(__name__)

# Initialize settings
settings = get_settings()

# Create FastAPI app
app = FastAPI(
    title="ETL Pipeline API",
    description="REST API for ETL data pipeline with clean architecture",
    version="2.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def add_request_id(request: Request, call_next):
    """Add request ID and timing to all responses."""
    request_id = str(uuid.uuid4())
    request.state.request_id = request_id
    request.state.start_time = time.time()
    
    response = await call_next(request)
    
    latency_ms = (time.time() - request.state.start_time) * 1000
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Response-Time-MS"] = str(int(latency_ms))
    
    return response


@app.middleware("http")
async def add_db_manager(request: Request, call_next):
    """Inject database manager into request state."""
    request.state.db_manager = get_db_manager()
    return await call_next(request)


# Include routers
app.include_router(data.router)
app.include_router(health.router)
app.include_router(stats.router)


@app.get("/")
async def root(request: Request) -> Dict[str, Any]:
    """Root endpoint with API information."""
    return {
        "request_id": request.state.request_id,
        "name": "ETL Pipeline API",
        "version": "2.0.0",
        "endpoints": {
            "health": "/health",
            "data": "/data",
            "stats": "/stats",
            "stats_by_source": "/stats/by-source/{source_type}",
            "checkpoint_stats": "/stats/checkpoints",
            "daily_stats": "/stats/daily"
        }
    }


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """Handle unexpected exceptions."""
    request_id = getattr(request.state, "request_id", str(uuid.uuid4()))
    logger.error(f"Unhandled exception (request_id: {request_id}): {exc}")
    
    return JSONResponse(
        status_code=500,
        content={
            "request_id": request_id,
            "error": "Internal server error",
            "detail": str(exc) if settings.log_level == "DEBUG" else None
        }
    )


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown."""
    close_db_manager()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
