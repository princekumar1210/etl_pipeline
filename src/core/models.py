"""Enhanced SQLAlchemy ORM models with checkpoint support."""
from sqlalchemy import Column, String, Integer, DateTime, JSON, Text, Index, create_engine, Float
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime

Base = declarative_base()


class RawData(Base):
    """Raw data storage table."""
    
    __tablename__ = "raw_data"
    
    id = Column(String, primary_key=True)
    source_type = Column(String(20), nullable=False, index=True)
    source_id = Column(String(255), nullable=False, index=True)
    raw_data = Column(JSON, nullable=False)
    ingestion_timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    ingestion_batch_id = Column(String(100), nullable=False, index=True)
    raw_record_hash = Column(String(64), nullable=False, unique=True, index=True)
    
    __table_args__ = (
        Index("idx_raw_data_source_batch", "source_type", "ingestion_batch_id"),
        Index("idx_raw_data_hash", "raw_record_hash"),
    )


class NormalizedData(Base):
    """Normalized data storage table."""
    
    __tablename__ = "normalized_data"
    
    id = Column(String, primary_key=True)
    name = Column(String(255), nullable=False, index=True)
    email = Column(String(255), index=True)
    phone = Column(String(50))
    address = Column(String(500))
    city = Column(String(100), index=True)
    state = Column(String(100))
    country = Column(String(100), index=True)
    postal_code = Column(String(20))
    organization = Column(String(255), index=True)
    source_type = Column(String(20), nullable=False, index=True)
    source_id = Column(String(255), nullable=False, index=True)
    external_id = Column(String(255), unique=True, index=True)
    created_at = Column(DateTime)
    updated_at = Column(DateTime, default=datetime.utcnow, index=True)
    metadata = Column(JSON, default={})
    
    __table_args__ = (
        Index("idx_normalized_data_source", "source_type", "source_id"),
        Index("idx_normalized_data_external_id", "external_id"),
        Index("idx_normalized_data_email", "email"),
    )


class IngestionStatus(Base):
    """Ingestion status tracking table."""
    
    __tablename__ = "ingestion_status"
    
    batch_id = Column(String(100), primary_key=True)
    source_type = Column(String(20), nullable=False, index=True)
    total_records = Column(Integer, default=0)
    successfully_processed = Column(Integer, default=0)
    failed_records = Column(Integer, default=0)
    skipped_duplicates = Column(Integer, default=0)
    start_time = Column(DateTime, default=datetime.utcnow)
    end_time = Column(DateTime)
    status = Column(String(50), default="pending", index=True)
    error_message = Column(Text)
    duration_seconds = Column(Float)
    
    __table_args__ = (
        Index("idx_ingestion_status_source_type", "source_type"),
        Index("idx_ingestion_status_timestamp", "start_time"),
    )


class IncrementalState(Base):
    """Track incremental ingestion state."""
    
    __tablename__ = "incremental_state"
    
    id = Column(String, primary_key=True)
    source_type = Column(String(20), nullable=False, unique=True)
    last_processed_timestamp = Column(DateTime)
    last_processed_id = Column(String(255))
    last_successful_batch = Column(String(100))
    checkpoint_data = Column(JSON, default={})
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    __table_args__ = (
        Index("idx_incremental_state_source", "source_type"),
    )


class Checkpoint(Base):
    """Checkpoint table for resume-on-failure logic."""
    
    __tablename__ = "checkpoint"
    
    checkpoint_id = Column(String(100), primary_key=True)
    source_type = Column(String(20), nullable=False, index=True)
    batch_id = Column(String(100), nullable=False, index=True)
    record_count = Column(Integer, default=0)
    last_record_id = Column(String(255))
    last_timestamp = Column(DateTime)
    status = Column(String(50), nullable=False, index=True)  # pending, in_progress, completed, failed
    error_message = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    __table_args__ = (
        Index("idx_checkpoint_source_batch", "source_type", "batch_id"),
        Index("idx_checkpoint_status", "status"),
    )
