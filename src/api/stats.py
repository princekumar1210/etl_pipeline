"""Routes for statistics endpoints."""
from fastapi import APIRouter, Query, HTTPException, Request
from typing import Optional, Dict, Any
from datetime import datetime
import time
from sqlalchemy import func

from src.database.db import DatabaseManager
from src.database.models import NormalizedData, IngestionStatus, Checkpoint
from src.services import StatsService

router = APIRouter(prefix="/stats", tags=["statistics"])


@router.get("")
async def get_stats(
    request: Request,
    db_manager: DatabaseManager,
    days: int = Query(30, ge=1, le=365, description="Days of history to include")
) -> Dict[str, Any]:
    """
    Get ETL pipeline statistics.
    
    Args:
        days: Number of days of history to include (1-365)
    
    Returns:
        Comprehensive ETL statistics including records processed, duration, success rates
    """
    request_id = request.state.request_id
    start_time = request.state.start_time
    
    try:
        with db_manager.get_session() as session:
            stats_service = StatsService(session)
            etl_stats = stats_service.get_etl_stats(days=days)
            
            return {
                "request_id": request_id,
                "timestamp": datetime.utcnow().isoformat(),
                "api_latency_ms": int((time.time() - start_time) * 1000),
                "period_days": days,
                "data": {
                    "total_records": etl_stats.total_records,
                    "total_batches": etl_stats.total_batches,
                    "successful_batches": etl_stats.successful_batches,
                    "failed_batches": etl_stats.failed_batches,
                    "success_rate_percent": round(etl_stats.success_rate, 2),
                    "total_duration_seconds": round(etl_stats.total_duration_seconds, 2),
                    "avg_processing_time_seconds": round(etl_stats.avg_processing_time, 2),
                    "records_by_source": etl_stats.records_by_source,
                    "last_run_time": etl_stats.last_run_time.isoformat() if etl_stats.last_run_time else None,
                    "last_run_status": etl_stats.last_run_status
                }
            }
    
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error fetching statistics: {str(e)}"
        )


@router.get("/by-source/{source_type}")
async def get_source_stats(
    source_type: str,
    request: Request,
    db_manager: DatabaseManager
) -> Dict[str, Any]:
    """Get statistics for a specific data source."""
    request_id = request.state.request_id
    start_time = request.state.start_time
    
    try:
        with db_manager.get_session() as session:
            stats_service = StatsService(session)
            source_stats = stats_service.get_source_stats(source_type)
            
            return {
                "request_id": request_id,
                "timestamp": datetime.utcnow().isoformat(),
                "api_latency_ms": int((time.time() - start_time) * 1000),
                "data": source_stats
            }
    
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error fetching source statistics: {str(e)}"
        )


@router.get("/checkpoints")
async def get_checkpoint_stats(
    request: Request,
    db_manager: DatabaseManager
) -> Dict[str, Any]:
    """Get statistics about checkpoint recovery operations."""
    request_id = request.state.request_id
    start_time = request.state.start_time
    
    try:
        with db_manager.get_session() as session:
            stats_service = StatsService(session)
            checkpoint_stats = stats_service.get_checkpoint_stats()
            
            return {
                "request_id": request_id,
                "timestamp": datetime.utcnow().isoformat(),
                "api_latency_ms": int((time.time() - start_time) * 1000),
                "data": checkpoint_stats
            }
    
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error fetching checkpoint statistics: {str(e)}"
        )


@router.get("/daily")
async def get_daily_stats(
    request: Request,
    db_manager: DatabaseManager,
    days: int = Query(7, ge=1, le=90, description="Days of daily stats to retrieve")
) -> Dict[str, Any]:
    """Get daily breakdown of ETL statistics."""
    request_id = request.state.request_id
    start_time = request.state.start_time
    
    try:
        with db_manager.get_session() as session:
            stats_service = StatsService(session)
            daily_stats = stats_service.get_daily_stats(days=days)
            
            return {
                "request_id": request_id,
                "timestamp": datetime.utcnow().isoformat(),
                "api_latency_ms": int((time.time() - start_time) * 1000),
                "period_days": days,
                "data": daily_stats
            }
    
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error fetching daily statistics: {str(e)}"
        )
