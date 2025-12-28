"""Routes for health check endpoints."""
from fastapi import APIRouter, Request
from typing import Dict, Any
from datetime import datetime
import time
import logging

from src.database.db import DatabaseManager
from src.database.models import IngestionStatus

logger = logging.getLogger(__name__)
router = APIRouter(tags=["health"])


@router.get("/health")
async def health_check(
    request: Request,
    db_manager: DatabaseManager
) -> Dict[str, Any]:
    """
    Health check endpoint.
    
    Returns:
        Database connectivity status and ETL last-run status
    """
    request_id = request.state.request_id
    start_time = request.state.start_time
    
    health_status = {
        "request_id": request_id,
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "database": {
            "connected": False,
            "message": ""
        },
        "etl": {
            "last_run": None,
            "last_status": None,
            "records_processed": 0
        },
        "api_latency_ms": int((time.time() - start_time) * 1000)
    }
    
    try:
        # Check database connectivity
        if db_manager.health_check():
            health_status["database"]["connected"] = True
            health_status["database"]["message"] = "PostgreSQL connection successful"
        else:
            health_status["database"]["message"] = "PostgreSQL connection failed"
            health_status["status"] = "degraded"
    except Exception as e:
        health_status["database"]["message"] = f"Database error: {str(e)}"
        health_status["status"] = "unhealthy"
        logger.error(f"Health check database error: {e}")
    
    try:
        # Get ETL last run status
        with db_manager.get_session() as session:
            last_run = session.query(IngestionStatus).order_by(
                IngestionStatus.start_time.desc()
            ).first()
            
            if last_run:
                health_status["etl"]["last_run"] = last_run.start_time.isoformat()
                health_status["etl"]["last_status"] = last_run.status
                health_status["etl"]["records_processed"] = last_run.successfully_processed
    except Exception as e:
        logger.error(f"Error fetching ETL status: {e}")
    
    status_code = 200 if health_status["status"] == "healthy" else (
        503 if health_status["status"] == "unhealthy" else 200
    )
    
    from fastapi.responses import JSONResponse
    return JSONResponse(content=health_status, status_code=status_code)
