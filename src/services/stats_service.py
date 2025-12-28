"""Statistics service for ETL pipeline metrics and aggregations."""
import logging
from datetime import datetime, timedelta
from typing import Dict, Any, Optional
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from src.core.models import IngestionStatus, NormalizedData, Checkpoint
from src.schemas.models import ETLStatsModel

logger = logging.getLogger(__name__)


class StatsService:
    """Calculates and aggregates ETL statistics."""
    
    def __init__(self, db_session: Session):
        """Initialize stats service."""
        self.db_session = db_session
    
    def get_etl_stats(
        self,
        days: int = 30
    ) -> ETLStatsModel:
        """
        Get comprehensive ETL statistics.
        
        Args:
            days: Number of days to include in stats
        
        Returns:
            ETLStatsModel with aggregated metrics
        """
        try:
            since = datetime.utcnow() - timedelta(days=days)
            
            # Query ingestion status for time period
            status_query = self.db_session.query(IngestionStatus).filter(
                IngestionStatus.start_time >= since
            )
            status_records = status_query.all()
            
            # Calculate total records
            total_records = sum(
                s.successfully_processed for s in status_records
            )
            
            # Count batches by status
            total_batches = len(status_records)
            successful_batches = sum(
                1 for s in status_records if s.status == "success"
            )
            failed_batches = sum(
                1 for s in status_records if s.status == "failed"
            )
            
            # Calculate timing metrics
            durations = [
                s.duration_seconds for s in status_records 
                if s.duration_seconds is not None
            ]
            
            total_duration_seconds = sum(durations) if durations else 0
            avg_processing_time = (
                total_duration_seconds / len(durations)
                if durations else 0
            )
            
            # Get records by source
            records_by_source = self._get_records_by_source(since)
            
            # Get last run
            last_run = status_query.order_by(
                IngestionStatus.end_time.desc()
            ).first()
            
            last_run_time = None
            last_run_status = None
            if last_run:
                last_run_time = last_run.end_time
                last_run_status = last_run.status
            
            # Calculate success rate
            success_rate = (
                (successful_batches / total_batches * 100) if total_batches > 0
                else 0
            )
            
            logger.info(
                f"Calculated ETL stats: {total_records} records, "
                f"{total_batches} batches, {success_rate:.1f}% success rate"
            )
            
            return ETLStatsModel(
                total_records=total_records,
                total_batches=total_batches,
                successful_batches=successful_batches,
                failed_batches=failed_batches,
                last_run_time=last_run_time,
                last_run_status=last_run_status,
                total_duration_seconds=total_duration_seconds,
                records_by_source=records_by_source,
                success_rate=success_rate,
                avg_processing_time=avg_processing_time
            )
        
        except Exception as e:
            logger.error(f"Failed to calculate ETL stats: {e}")
            raise
    
    def get_source_stats(self, source_type: str) -> Dict[str, Any]:
        """
        Get statistics for a specific data source.
        
        Args:
            source_type: Type of source (api, csv, json_api)
        
        Returns:
            Dictionary with source-specific metrics
        """
        try:
            # Count records
            record_count = self.db_session.query(func.count(NormalizedData.id)).filter(
                NormalizedData.source_type == source_type
            ).scalar()
            
            # Get recent ingestions
            statuses = self.db_session.query(IngestionStatus).filter(
                IngestionStatus.source_type == source_type
            ).order_by(IngestionStatus.end_time.desc()).limit(10).all()
            
            successful = sum(1 for s in statuses if s.status == "success")
            failed = sum(1 for s in statuses if s.status == "failed")
            
            last_ingestion = statuses[0] if statuses else None
            
            avg_records_per_batch = (
                record_count / len(statuses) if statuses else 0
            )
            
            return {
                "source_type": source_type,
                "total_records": record_count,
                "recent_ingestions": len(statuses),
                "successful_ingestions": successful,
                "failed_ingestions": failed,
                "last_ingestion_time": last_ingestion.end_time if last_ingestion else None,
                "last_ingestion_status": last_ingestion.status if last_ingestion else None,
                "avg_records_per_batch": avg_records_per_batch
            }
        
        except Exception as e:
            logger.error(f"Failed to get source stats for {source_type}: {e}")
            raise
    
    def get_checkpoint_stats(self) -> Dict[str, Any]:
        """Get statistics about checkpoint recovery operations."""
        try:
            total_checkpoints = self.db_session.query(func.count(Checkpoint.checkpoint_id)).scalar()
            
            pending = self.db_session.query(func.count(Checkpoint.checkpoint_id)).filter(
                Checkpoint.status == "pending"
            ).scalar()
            
            in_progress = self.db_session.query(func.count(Checkpoint.checkpoint_id)).filter(
                Checkpoint.status == "in_progress"
            ).scalar()
            
            completed = self.db_session.query(func.count(Checkpoint.checkpoint_id)).filter(
                Checkpoint.status == "completed"
            ).scalar()
            
            failed = self.db_session.query(func.count(Checkpoint.checkpoint_id)).filter(
                Checkpoint.status == "failed"
            ).scalar()
            
            return {
                "total_checkpoints": total_checkpoints,
                "pending": pending,
                "in_progress": in_progress,
                "completed": completed,
                "failed": failed,
                "completion_rate": (
                    (completed / total_checkpoints * 100) if total_checkpoints > 0 else 0
                )
            }
        
        except Exception as e:
            logger.error(f"Failed to get checkpoint stats: {e}")
            raise
    
    def get_daily_stats(self, days: int = 7) -> Dict[str, Any]:
        """
        Get daily breakdown of ETL statistics.
        
        Args:
            days: Number of days to include
        
        Returns:
            Dictionary with per-day metrics
        """
        try:
            since = datetime.utcnow() - timedelta(days=days)
            
            statuses = self.db_session.query(IngestionStatus).filter(
                IngestionStatus.start_time >= since
            ).all()
            
            # Group by day
            daily_stats = {}
            for status in statuses:
                day_key = status.start_time.date().isoformat()
                
                if day_key not in daily_stats:
                    daily_stats[day_key] = {
                        "total_records": 0,
                        "batches": 0,
                        "successful": 0,
                        "failed": 0,
                        "total_duration": 0
                    }
                
                daily_stats[day_key]["total_records"] += status.successfully_processed
                daily_stats[day_key]["batches"] += 1
                
                if status.status == "success":
                    daily_stats[day_key]["successful"] += 1
                else:
                    daily_stats[day_key]["failed"] += 1
                
                if status.duration_seconds:
                    daily_stats[day_key]["total_duration"] += status.duration_seconds
            
            logger.info(f"Generated daily stats for {len(daily_stats)} days")
            return daily_stats
        
        except Exception as e:
            logger.error(f"Failed to get daily stats: {e}")
            raise
    
    def _get_records_by_source(
        self,
        since: datetime
    ) -> Dict[str, int]:
        """Get record count breakdown by source."""
        try:
            sources = self.db_session.query(
                NormalizedData.source_type,
                func.count(NormalizedData.id).label("count")
            ).filter(
                NormalizedData.created_at >= since
            ).group_by(
                NormalizedData.source_type
            ).all()
            
            return {source: count for source, count in sources}
        
        except Exception as e:
            logger.error(f"Failed to get records by source: {e}")
            return {}
