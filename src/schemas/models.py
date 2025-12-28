"""Enhanced Pydantic schemas for data validation and normalization."""
from pydantic import BaseModel, Field, field_validator
from datetime import datetime
from typing import Optional, Dict, Any, List
from enum import Enum


class DataSourceType(str, Enum):
    """Enum for data source types."""
    API = "api"
    CSV = "csv"
    JSON_API = "json_api"
    RSS = "rss"


class RawDataModel(BaseModel):
    """Schema for raw data storage."""
    
    source_type: DataSourceType
    source_id: str
    raw_data: Dict[str, Any]
    ingestion_timestamp: datetime = Field(default_factory=datetime.utcnow)
    ingestion_batch_id: str
    raw_record_hash: str
    
    class Config:
        from_attributes = True


class NormalizedDataModel(BaseModel):
    """Unified schema for normalized data across all sources."""
    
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
        v = str(v).strip().lower()
        if "@" not in v or "." not in v.split("@")[1]:
            raise ValueError("Invalid email format")
        return v
    
    @field_validator("name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        """Normalize name field."""
        if not v or not str(v).strip():
            raise ValueError("Name cannot be empty")
        return str(v).strip().title()
    
    @field_validator("postal_code")
    @classmethod
    def validate_postal_code(cls, v: Optional[str]) -> Optional[str]:
        """Normalize postal code."""
        if v is None:
            return None
        return str(v).strip().upper()
    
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
    status: str
    error_message: Optional[str] = None
    
    class Config:
        from_attributes = True


class CheckpointModel(BaseModel):
    """Schema for checkpoint tracking."""
    
    checkpoint_id: str
    source_type: DataSourceType
    batch_id: str
    record_count: int
    last_record_id: Optional[str] = None
    last_timestamp: Optional[datetime] = None
    status: str  # "pending", "in_progress", "completed", "failed"
    error_message: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    
    class Config:
        from_attributes = True


class ETLStatsModel(BaseModel):
    """Enhanced statistics model."""
    
    total_records: int
    total_batches: int
    successful_batches: int
    failed_batches: int
    last_run_time: Optional[datetime] = None
    last_run_status: Optional[str] = None
    total_duration_seconds: float
    records_by_source: Dict[str, int]
    success_rate: float
    avg_processing_time: float
    
    class Config:
        from_attributes = True
