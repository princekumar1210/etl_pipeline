"""Pydantic schemas for data validation and normalization."""
from pydantic import BaseModel, Field, validator, field_validator
from datetime import datetime
from typing import Optional, Dict, Any, List
from enum import Enum


class DataSourceType(str, Enum):
    """Enum for data source types."""
    API = "api"
    CSV = "csv"


class RawDataModel(BaseModel):
    """Schema for raw data storage."""
    
    source_type: DataSourceType
    source_id: str
    raw_data: Dict[str, Any]
    ingestion_timestamp: datetime = Field(default_factory=datetime.utcnow)
    ingestion_batch_id: str
    raw_record_hash: str  # For deduplication
    
    class Config:
        from_attributes = True


class NormalizedDataModel(BaseModel):
    """Unified schema for normalized data."""
    
    id: Optional[str] = None
    name: str
    email: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    country: Optional[str] = None
    postal_code: Optional[str] = None
    organization: Optional[str] = None
    source_type: DataSourceType
    source_id: str
    external_id: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    metadata: Dict[str, Any] = Field(default_factory=dict)
    
    @field_validator("email")
    @classmethod
    def validate_email(cls, v: Optional[str]) -> Optional[str]:
        """Validate email format."""
        if v is None:
            return None
        if "@" not in v or "." not in v.split("@")[1]:
            raise ValueError("Invalid email format")
        return v.lower().strip()
    
    @field_validator("name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        """Normalize name field."""
        if not v or not v.strip():
            raise ValueError("Name cannot be empty")
        return v.strip().title()
    
    @field_validator("postal_code")
    @classmethod
    def validate_postal_code(cls, v: Optional[str]) -> Optional[str]:
        """Normalize postal code."""
        if v is None:
            return None
        return v.strip().upper()
    
    class Config:
        from_attributes = True


class APIResponseModel(BaseModel):
    """Schema for API response parsing."""
    
    status: int
    data: List[Dict[str, Any]]
    pagination: Optional[Dict[str, Any]] = None
    timestamp: Optional[datetime] = None
    
    class Config:
        from_attributes = True


class IngestionStatusModel(BaseModel):
    """Schema for tracking ingestion status."""
    
    batch_id: str
    source_type: DataSourceType
    total_records: int
    successfully_processed: int
    failed_records: int
    skipped_duplicates: int
    start_time: datetime
    end_time: Optional[datetime] = None
    status: str  # pending, processing, completed, failed
    error_message: Optional[str] = None
    
    class Config:
        from_attributes = True
