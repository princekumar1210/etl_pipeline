"""Routes for data endpoints."""
from fastapi import APIRouter, Query, HTTPException, Request
from typing import Optional, Dict, Any
from datetime import datetime
import time
from sqlalchemy import or_

from src.database.db import DatabaseManager
from src.database.models import NormalizedData

router = APIRouter(prefix="/data", tags=["data"])


@router.get("")
async def get_data(
    request: Request,
    db_manager: DatabaseManager,
    page: int = Query(1, ge=1, description="Page number (1-indexed)"),
    page_size: int = Query(10, ge=1, le=100, description="Records per page"),
    source_type: Optional[str] = Query(None, description="Filter by source type (api/csv/json_api)"),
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
        source_type: Filter by API, CSV, or JSON API source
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
        raise HTTPException(
            status_code=500,
            detail=f"Database error: {str(e)}"
        )
