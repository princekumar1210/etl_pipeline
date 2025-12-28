"""Checkpoint service for managing ETL state and resumable operations."""
import logging
from datetime import datetime
from typing import Optional, List, Dict, Any
from sqlalchemy import select
from sqlalchemy.orm import Session

from src.core.models import Checkpoint, IncrementalState
from src.schemas.models import CheckpointModel

logger = logging.getLogger(__name__)


class CheckpointService:
    """Manages checkpoints for fault-tolerant ETL operations."""
    
    def __init__(self, db_session: Session):
        """Initialize checkpoint service."""
        self.db_session = db_session
    
    def create_checkpoint(
        self,
        source_type: str,
        batch_id: str,
        record_count: int = 0
    ) -> CheckpointModel:
        """
        Create a new checkpoint for an ingestion operation.
        
        Args:
            source_type: Type of data source (api, csv, json_api)
            batch_id: Unique batch identifier
            record_count: Number of records in batch
        
        Returns:
            CheckpointModel
        """
        try:
            checkpoint = Checkpoint(
                source_type=source_type,
                batch_id=batch_id,
                record_count=record_count,
                status="pending",
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            )
            
            self.db_session.add(checkpoint)
            self.db_session.commit()
            
            logger.info(
                f"Created checkpoint: {checkpoint.checkpoint_id} "
                f"for {source_type} batch {batch_id}"
            )
            
            return self._to_model(checkpoint)
        
        except Exception as e:
            self.db_session.rollback()
            logger.error(f"Failed to create checkpoint: {e}")
            raise
    
    def start_checkpoint(
        self,
        checkpoint_id: int
    ) -> Optional[CheckpointModel]:
        """
        Mark checkpoint as in_progress.
        
        Args:
            checkpoint_id: ID of checkpoint to start
        
        Returns:
            Updated CheckpointModel
        """
        try:
            checkpoint = self.db_session.query(Checkpoint).filter_by(
                checkpoint_id=checkpoint_id
            ).first()
            
            if not checkpoint:
                logger.warning(f"Checkpoint not found: {checkpoint_id}")
                return None
            
            checkpoint.status = "in_progress"
            checkpoint.updated_at = datetime.utcnow()
            
            self.db_session.commit()
            logger.info(f"Started checkpoint {checkpoint_id}")
            
            return self._to_model(checkpoint)
        
        except Exception as e:
            self.db_session.rollback()
            logger.error(f"Failed to start checkpoint: {e}")
            raise
    
    def complete_checkpoint(
        self,
        checkpoint_id: int,
        last_record_id: Optional[str] = None,
        last_timestamp: Optional[datetime] = None
    ) -> Optional[CheckpointModel]:
        """
        Mark checkpoint as completed successfully.
        
        Args:
            checkpoint_id: ID of checkpoint
            last_record_id: Last processed record ID
            last_timestamp: Timestamp of last processed record
        
        Returns:
            Updated CheckpointModel
        """
        try:
            checkpoint = self.db_session.query(Checkpoint).filter_by(
                checkpoint_id=checkpoint_id
            ).first()
            
            if not checkpoint:
                logger.warning(f"Checkpoint not found: {checkpoint_id}")
                return None
            
            checkpoint.status = "completed"
            checkpoint.last_record_id = last_record_id
            checkpoint.last_timestamp = last_timestamp
            checkpoint.error_message = None
            checkpoint.updated_at = datetime.utcnow()
            
            self.db_session.commit()
            logger.info(f"Completed checkpoint {checkpoint_id}")
            
            return self._to_model(checkpoint)
        
        except Exception as e:
            self.db_session.rollback()
            logger.error(f"Failed to complete checkpoint: {e}")
            raise
    
    def fail_checkpoint(
        self,
        checkpoint_id: int,
        error_message: str
    ) -> Optional[CheckpointModel]:
        """
        Mark checkpoint as failed with error details.
        
        Args:
            checkpoint_id: ID of checkpoint
            error_message: Error description
        
        Returns:
            Updated CheckpointModel
        """
        try:
            checkpoint = self.db_session.query(Checkpoint).filter_by(
                checkpoint_id=checkpoint_id
            ).first()
            
            if not checkpoint:
                logger.warning(f"Checkpoint not found: {checkpoint_id}")
                return None
            
            checkpoint.status = "failed"
            checkpoint.error_message = error_message
            checkpoint.updated_at = datetime.utcnow()
            
            self.db_session.commit()
            logger.warning(f"Failed checkpoint {checkpoint_id}: {error_message}")
            
            return self._to_model(checkpoint)
        
        except Exception as e:
            self.db_session.rollback()
            logger.error(f"Failed to mark checkpoint as failed: {e}")
            raise
    
    def get_checkpoint(self, checkpoint_id: int) -> Optional[CheckpointModel]:
        """Get checkpoint by ID."""
        try:
            checkpoint = self.db_session.query(Checkpoint).filter_by(
                checkpoint_id=checkpoint_id
            ).first()
            
            return self._to_model(checkpoint) if checkpoint else None
        
        except Exception as e:
            logger.error(f"Failed to get checkpoint: {e}")
            raise
    
    def get_pending_checkpoints(
        self,
        source_type: Optional[str] = None
    ) -> List[CheckpointModel]:
        """
        Get pending checkpoints to resume.
        
        Args:
            source_type: Filter by source type
        
        Returns:
            List of pending CheckpointModels
        """
        try:
            query = self.db_session.query(Checkpoint).filter(
                Checkpoint.status.in_(["pending", "in_progress"])
            )
            
            if source_type:
                query = query.filter_by(source_type=source_type)
            
            checkpoints = query.all()
            return [self._to_model(cp) for cp in checkpoints]
        
        except Exception as e:
            logger.error(f"Failed to get pending checkpoints: {e}")
            raise
    
    def get_source_checkpoints(self, source_type: str) -> List[CheckpointModel]:
        """Get all checkpoints for a source."""
        try:
            checkpoints = self.db_session.query(Checkpoint).filter_by(
                source_type=source_type
            ).order_by(Checkpoint.created_at.desc()).all()
            
            return [self._to_model(cp) for cp in checkpoints]
        
        except Exception as e:
            logger.error(f"Failed to get source checkpoints: {e}")
            raise
    
    def get_last_checkpoint(self, source_type: str) -> Optional[CheckpointModel]:
        """Get most recent checkpoint for a source."""
        try:
            checkpoint = self.db_session.query(Checkpoint).filter_by(
                source_type=source_type
            ).order_by(Checkpoint.created_at.desc()).first()
            
            return self._to_model(checkpoint) if checkpoint else None
        
        except Exception as e:
            logger.error(f"Failed to get last checkpoint: {e}")
            raise
    
    def cleanup_old_checkpoints(
        self,
        keep_count: int = 10
    ) -> int:
        """
        Remove old completed checkpoints, keeping most recent N.
        
        Args:
            keep_count: Number of recent checkpoints to keep per source
        
        Returns:
            Number of checkpoints deleted
        """
        try:
            # Get distinct sources
            sources = self.db_session.query(Checkpoint.source_type).distinct().all()
            deleted_count = 0
            
            for (source_type,) in sources:
                # Get checkpoints ordered by creation date
                checkpoints = self.db_session.query(Checkpoint).filter_by(
                    source_type=source_type,
                    status="completed"
                ).order_by(Checkpoint.created_at.desc()).all()
                
                # Keep first keep_count, delete rest
                for checkpoint in checkpoints[keep_count:]:
                    self.db_session.delete(checkpoint)
                    deleted_count += 1
            
            self.db_session.commit()
            logger.info(f"Cleaned up {deleted_count} old checkpoints")
            
            return deleted_count
        
        except Exception as e:
            self.db_session.rollback()
            logger.error(f"Failed to cleanup checkpoints: {e}")
            raise
    
    def _to_model(self, checkpoint: Checkpoint) -> CheckpointModel:
        """Convert ORM model to Pydantic model."""
        return CheckpointModel(
            checkpoint_id=checkpoint.checkpoint_id,
            source_type=checkpoint.source_type,
            batch_id=checkpoint.batch_id,
            record_count=checkpoint.record_count,
            last_record_id=checkpoint.last_record_id,
            last_timestamp=checkpoint.last_timestamp,
            status=checkpoint.status,
            error_message=checkpoint.error_message,
            created_at=checkpoint.created_at,
            updated_at=checkpoint.updated_at
        )
