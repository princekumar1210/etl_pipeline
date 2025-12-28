"""Main ETL pipeline orchestration."""
import logging
import uuid
from datetime import datetime
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session

from .config import Settings
from .connectors.api_connector import APIConnector, calculate_record_hash as api_hash
from .connectors.csv_connector import CSVConnector, calculate_record_hash as csv_hash
from .models.schemas import (
    DataSourceType,
    RawDataModel,
    NormalizedDataModel,
    IngestionStatusModel
)
from .database.db import DatabaseManager
from .database.models import RawData, NormalizedData, IngestionStatus, IncrementalState

logger = logging.getLogger(__name__)


class ETLPipeline:
    """Main ETL pipeline class."""
    
    def __init__(self, settings: Settings):
        """Initialize ETL pipeline."""
        self.settings = settings
        self.db_manager = DatabaseManager(settings.database_url)
        self.batch_id = str(uuid.uuid4())
        self.api_connector = None
        self.csv_connector = None
        
        logger.info(f"ETL Pipeline initialized with batch_id: {self.batch_id}")
    
    def setup(self):
        """Setup pipeline components."""
        # Initialize database
        self.db_manager.init_db()
        
        if not self.db_manager.health_check():
            raise RuntimeError("Database connection failed")
        
        # Initialize connectors
        self.api_connector = APIConnector(
            base_url=self.settings.api_base_url,
            api_key=self.settings.api_key,
            timeout=self.settings.api_timeout,
            max_retries=self.settings.max_retries
        )
        
        if self.api_connector.test_connection():
            logger.info("API connection established")
        else:
            logger.warning("API connection test failed, but pipeline will continue")
        
        self.csv_connector = CSVConnector(self.settings.csv_source_path)
        
        logger.info("ETL Pipeline setup completed")
    
    def run(self, incremental: bool = True):
        """
        Run the complete ETL pipeline.
        
        Args:
            incremental: Only process new/updated data if True
        """
        try:
            logger.info(f"Starting ETL pipeline run: {self.batch_id}")
            
            # Create ingestion status record
            status_record = self._create_status_record()
            
            with self.db_manager.get_session() as session:
                session.add(status_record)
                session.commit()
            
            # Process API data
            api_raw_count = self._process_api_source(incremental)
            
            # Process CSV data
            csv_raw_count = self._process_csv_source(incremental)
            
            # Update status
            total_raw = api_raw_count + csv_raw_count
            logger.info(
                f"ETL pipeline completed. Total raw records: {total_raw}, "
                f"API: {api_raw_count}, CSV: {csv_raw_count}"
            )
            
            # Update ingestion status
            self._update_status_record(
                total_raw, api_raw_count + csv_raw_count, 0, "completed"
            )
        
        except Exception as e:
            logger.error(f"ETL pipeline failed: {e}")
            self._update_status_record(0, 0, 0, "failed", str(e))
            raise
    
    def _process_api_source(self, incremental: bool = True) -> int:
        """Process data from API source."""
        logger.info("Processing API source")
        
        raw_records = 0
        try:
            # Get incremental state
            since = None
            if incremental:
                since = self._get_last_processed_timestamp(DataSourceType.API)
            
            # Fetch data from API
            api_data = self.api_connector.fetch_data(
                endpoint="/api/users",  # Customize endpoint
                since=since
            )
            
            if not api_data:
                logger.info("No new data from API")
                return 0
            
            # Store raw data
            raw_records = self._store_raw_data(
                api_data,
                DataSourceType.API
            )
            
            # Normalize and store
            self._normalize_and_store(
                api_data,
                DataSourceType.API
            )
            
            # Update incremental state
            self._update_incremental_state(DataSourceType.API, api_data)
            
            logger.info(f"API processing completed: {raw_records} records stored")
        
        except Exception as e:
            logger.error(f"API source processing failed: {e}")
            raise
        
        return raw_records
    
    def _process_csv_source(self, incremental: bool = True) -> int:
        """Process data from CSV source."""
        logger.info("Processing CSV source")
        
        raw_records = 0
        try:
            # Read CSV data
            csv_data = self.csv_connector.read_data()
            
            if not csv_data:
                logger.info("No data in CSV file")
                return 0
            
            # Optional: Filter for incremental processing
            if incremental:
                csv_data = self._filter_incremental_data(csv_data, DataSourceType.CSV)
            
            # Store raw data
            raw_records = self._store_raw_data(
                csv_data,
                DataSourceType.CSV
            )
            
            # Normalize and store
            self._normalize_and_store(
                csv_data,
                DataSourceType.CSV
            )
            
            # Update incremental state
            self._update_incremental_state(DataSourceType.CSV, csv_data)
            
            logger.info(f"CSV processing completed: {raw_records} records stored")
        
        except Exception as e:
            logger.error(f"CSV source processing failed: {e}")
            raise
        
        return raw_records
    
    def _store_raw_data(
        self,
        records: List[Dict[str, Any]],
        source_type: DataSourceType
    ) -> int:
        """
        Store raw data in database.
        
        Returns:
            Number of records stored
        """
        stored_count = 0
        skipped_count = 0
        
        with self.db_manager.get_session() as session:
            for record in records:
                try:
                    # Calculate record hash
                    record_hash = api_hash(record) if source_type == DataSourceType.API else csv_hash(record)
                    
                    # Check if record already exists (deduplication)
                    existing = session.query(RawData).filter(
                        RawData.raw_record_hash == record_hash
                    ).first()
                    
                    if existing:
                        logger.debug(f"Skipping duplicate record: {record_hash}")
                        skipped_count += 1
                        continue
                    
                    # Create raw data record
                    raw_data_obj = RawData(
                        id=str(uuid.uuid4()),
                        source_type=source_type.value,
                        source_id=str(record.get("id", "unknown")),
                        raw_data=record,
                        ingestion_batch_id=self.batch_id,
                        raw_record_hash=record_hash
                    )
                    
                    session.add(raw_data_obj)
                    stored_count += 1
                    
                    # Batch commit for performance
                    if stored_count % self.settings.batch_size == 0:
                        session.commit()
                        logger.info(f"Committed {stored_count} raw records")
                
                except Exception as e:
                    logger.error(f"Error storing raw record: {e}")
                    session.rollback()
                    continue
            
            session.commit()
        
        logger.info(
            f"Stored {stored_count} raw records, skipped {skipped_count} duplicates"
        )
        return stored_count
    
    def _normalize_and_store(
        self,
        records: List[Dict[str, Any]],
        source_type: DataSourceType
    ):
        """Normalize and store data."""
        normalized_count = 0
        failed_count = 0
        
        with self.db_manager.get_session() as session:
            for record in records:
                try:
                    # Create normalized model (validates and cleans data)
                    normalized = NormalizedDataModel(
                        id=str(uuid.uuid4()),
                        name=record.get("name", "Unknown"),
                        email=record.get("email") or record.get("email_address"),
                        phone=record.get("phone") or record.get("phone_number"),
                        address=record.get("address") or record.get("street_address"),
                        city=record.get("city"),
                        state=record.get("state") or record.get("province"),
                        country=record.get("country"),
                        postal_code=record.get("postal_code") or record.get("zip"),
                        organization=record.get("organization") or record.get("company"),
                        source_type=source_type,
                        source_id=str(record.get("id", "unknown")),
                        external_id=record.get("id"),
                        created_at=record.get("created_at"),
                        metadata=record
                    )
                    
                    # Convert to ORM object
                    normalized_obj = NormalizedData(
                        id=normalized.id,
                        name=normalized.name,
                        email=normalized.email,
                        phone=normalized.phone,
                        address=normalized.address,
                        city=normalized.city,
                        state=normalized.state,
                        country=normalized.country,
                        postal_code=normalized.postal_code,
                        organization=normalized.organization,
                        source_type=source_type.value,
                        source_id=normalized.source_id,
                        external_id=normalized.external_id,
                        created_at=normalized.created_at,
                        metadata=normalized.metadata
                    )
                    
                    session.add(normalized_obj)
                    normalized_count += 1
                    
                    if normalized_count % self.settings.batch_size == 0:
                        session.commit()
                        logger.info(f"Committed {normalized_count} normalized records")
                
                except Exception as e:
                    logger.error(f"Error normalizing record: {e}")
                    failed_count += 1
                    continue
            
            session.commit()
        
        logger.info(f"Normalized and stored {normalized_count} records, {failed_count} failures")
    
    def _get_last_processed_timestamp(self, source_type: DataSourceType) -> Optional[datetime]:
        """Get the last processed timestamp for incremental ingestion."""
        with self.db_manager.get_session() as session:
            state = session.query(IncrementalState).filter(
                IncrementalState.source_type == source_type.value
            ).first()
            
            if state:
                return state.last_processed_timestamp
        
        return None
    
    def _filter_incremental_data(
        self,
        records: List[Dict[str, Any]],
        source_type: DataSourceType
    ) -> List[Dict[str, Any]]:
        """Filter records for incremental processing."""
        last_timestamp = self._get_last_processed_timestamp(source_type)
        
        if not last_timestamp:
            return records
        
        filtered = []
        for record in records:
            # Customize based on your timestamp field
            record_timestamp_str = record.get("updated_at") or record.get("created_at")
            if record_timestamp_str:
                try:
                    record_timestamp = datetime.fromisoformat(
                        str(record_timestamp_str).replace("Z", "+00:00")
                    )
                    if record_timestamp > last_timestamp:
                        filtered.append(record)
                except:
                    filtered.append(record)
            else:
                filtered.append(record)
        
        logger.info(f"Filtered {len(filtered)} records from {len(records)} total")
        return filtered
    
    def _update_incremental_state(
        self,
        source_type: DataSourceType,
        records: List[Dict[str, Any]]
    ):
        """Update incremental state after processing."""
        if not records:
            return
        
        with self.db_manager.get_session() as session:
            state = session.query(IncrementalState).filter(
                IncrementalState.source_type == source_type.value
            ).first()
            
            # Get the latest timestamp from records
            latest_timestamp = None
            for record in reversed(records):
                ts_str = record.get("updated_at") or record.get("created_at")
                if ts_str:
                    try:
                        latest_timestamp = datetime.fromisoformat(
                            str(ts_str).replace("Z", "+00:00")
                        )
                        break
                    except:
                        continue
            
            if state:
                state.last_processed_timestamp = latest_timestamp or datetime.utcnow()
                state.last_successful_batch = self.batch_id
            else:
                state = IncrementalState(
                    id=f"{source_type.value}_state",
                    source_type=source_type.value,
                    last_processed_timestamp=latest_timestamp or datetime.utcnow(),
                    last_successful_batch=self.batch_id
                )
                session.add(state)
            
            session.commit()
            logger.info(f"Updated incremental state for {source_type.value}")
    
    def _create_status_record(self) -> IngestionStatus:
        """Create initial ingestion status record."""
        return IngestionStatus(
            batch_id=self.batch_id,
            source_type="combined",
            status="processing",
            total_records=0,
            successfully_processed=0,
            failed_records=0,
            skipped_duplicates=0,
            start_time=datetime.utcnow()
        )
    
    def _update_status_record(
        self,
        total: int,
        processed: int,
        failed: int,
        status: str,
        error_message: Optional[str] = None
    ):
        """Update ingestion status record."""
        with self.db_manager.get_session() as session:
            status_rec = session.query(IngestionStatus).filter(
                IngestionStatus.batch_id == self.batch_id
            ).first()
            
            if status_rec:
                status_rec.total_records = total
                status_rec.successfully_processed = processed
                status_rec.failed_records = failed
                status_rec.status = status
                status_rec.error_message = error_message
                status_rec.end_time = datetime.utcnow()
                session.commit()
                logger.info(f"Updated status record: {status}")
    
    def close(self):
        """Cleanup resources."""
        if self.api_connector:
            self.api_connector.close()
        self.db_manager.close()
        logger.info("ETL Pipeline resources closed")
