"""FastAPI backend service for ETL pipeline."""
from fastapi import FastAPI, Query, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import logging
import time
import uuid
from datetime import datetime
from typing import List, Optional, Dict, Any
from sqlalchemy import func, or_
import psycopg2

from src.config import get_settings
from src.database.db import DatabaseManager
from src.database.models import NormalizedData, IngestionStatus

logger = logging.getLogger(__name__)

# Initialize settings
settings = get_settings()
db_manager = DatabaseManager(settings.database_url)

# Create FastAPI app
app = FastAPI(
    title="ETL Pipeline API",
    description="REST API for ETL data pipeline",
    version="1.0.0"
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
    """Add request ID to all responses."""
    request_id = str(uuid.uuid4())
    request.state.request_id = request_id
    request.state.start_time = time.time()
    
    response = await call_next(request)
    
    latency_ms = (time.time() - request.state.start_time) * 1000
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Response-Time-MS"] = str(int(latency_ms))
    
    return response


@app.get("/health")
async def health_check(request: Request) -> Dict[str, Any]:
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
    
    return JSONResponse(content=health_status, status_code=status_code)


@app.get("/data")
async def get_data(
    request: Request,
    page: int = Query(1, ge=1, description="Page number (1-indexed)"),
    page_size: int = Query(10, ge=1, le=100, description="Records per page"),
    source_type: Optional[str] = Query(None, description="Filter by source type (api/csv)"),
    email: Optional[str] = Query(None, description="Filter by email (partial match)"),
    city: Optional[str] = Query(None, description="Filter by city"),
    country: Optional[str] = Query(None, description="Filter by country"),
    search: Optional[str] = Query(None, description="Full-text search on name/email/organization"),
    sort_by: str = Query("updated_at", description="Sort field (name/created_at/updated_at)"),
    sort_order: str = Query("desc", regex="^(asc|desc)$", description="Sort order")
) -> Dict[str, Any]:
    """
    Get normalized data with pagination and filtering.
    
    Args:
        page: Page number (1-indexed)
        page_size: Number of records per page
        source_type: Filter by API or CSV source
        email: Filter by email (partial)
        city: Filter by city
        country: Filter by country
        search: Full-text search on name/email/organization
        sort_by: Field to sort by
        sort_order: Sort direction (asc/desc)
    
    Returns:
        Paginated data with metadata
    """
    request_id = request.state.request_id
    start_time = request.state.start_time
    
    try:
        with db_manager.get_session() as session:
            # Build query
            query = session.query(NormalizedData)
            
            # Apply filters
            if source_type:
                query = query.filter(NormalizedData.source_type == source_type)
            
            if email:
                query = query.filter(NormalizedData.email.ilike(f"%{email}%"))
            
            if city:
                query = query.filter(NormalizedData.city.ilike(f"%{city}%"))
            
            if country:
                query = query.filter(NormalizedData.country.ilike(f"%{country}%"))
            
            if search:
                search_pattern = f"%{search}%"
                query = query.filter(
                    or_(
                        NormalizedData.name.ilike(search_pattern),
                        NormalizedData.email.ilike(search_pattern),
                        NormalizedData.organization.ilike(search_pattern)
                    )
                )
            
            # Count total before pagination
            total_count = query.count()
            
            # Apply sorting
            if sort_by == "name":
                sort_column = NormalizedData.name
            elif sort_by == "created_at":
                sort_column = NormalizedData.created_at
            else:  # updated_at (default)
                sort_column = NormalizedData.updated_at
            
            if sort_order == "asc":
                query = query.order_by(sort_column.asc())
            else:
                query = query.order_by(sort_column.desc())
            
            # Apply pagination
            skip = (page - 1) * page_size
            records = query.offset(skip).limit(page_size).all()
            
            # Convert to dictionaries
            data = []
            for record in records:
                data.append({
                    "id": record.id,
                    "name": record.name,
                    "email": record.email,
                    "phone": record.phone,
                    "address": record.address,
                    "city": record.city,
                    "state": record.state,
                    "country": record.country,
                    "postal_code": record.postal_code,
                    "organization": record.organization,
                    "source_type": record.source_type,
                    "source_id": record.source_id,
                    "created_at": record.created_at.isoformat() if record.created_at else None,
                    "updated_at": record.updated_at.isoformat() if record.updated_at else None
                })
            
            # Calculate pagination info
            total_pages = (total_count + page_size - 1) // page_size
            
            # Build response
            response_data = {
                "request_id": request_id,
                "timestamp": datetime.utcnow().isoformat(),
                "api_latency_ms": int((time.time() - start_time) * 1000),
                "pagination": {
                    "page": page,
                    "page_size": page_size,
                    "total_count": total_count,
                    "total_pages": total_pages,
                    "has_next": page < total_pages,
                    "has_previous": page > 1
                },
                "filters": {
                    "source_type": source_type,
                    "email": email,
                    "city": city,
                    "country": country,
                    "search": search
                },
                "sort": {
                    "by": sort_by,
                    "order": sort_order
                },
                "data": data
            }
            
            return response_data
    
    except Exception as e:
        logger.error(f"Error fetching data: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Database error: {str(e)}"
        )


@app.get("/stats")
async def get_stats(request: Request) -> Dict[str, Any]:
    """Get ETL pipeline statistics."""
    request_id = request.state.request_id
    start_time = request.state.start_time
    
    try:
        with db_manager.get_session() as session:
            stats = {
                "request_id": request_id,
                "api_latency_ms": int((time.time() - start_time) * 1000),
                "data": {
                    "total_records": session.query(func.count(NormalizedData.id)).scalar() or 0,
                    "by_source": {},
                    "by_country": {}
                }
            }
            
            # Count by source
            source_counts = session.query(
                NormalizedData.source_type,
                func.count(NormalizedData.id)
            ).group_by(NormalizedData.source_type).all()
            
            for source_type, count in source_counts:
                stats["data"]["by_source"][source_type] = count
            
            # Count by country
            country_counts = session.query(
                NormalizedData.country,
                func.count(NormalizedData.id)
            ).filter(
                NormalizedData.country.isnot(None)
            ).group_by(NormalizedData.country).all()
            
            for country, count in country_counts:
                if country:
                    stats["data"]["by_country"][country] = count
            
            return stats
    
    except Exception as e:
        logger.error(f"Error fetching stats: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Database error: {str(e)}"
        )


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


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
