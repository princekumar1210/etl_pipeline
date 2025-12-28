"""Integration tests for ETL pipeline."""
import pytest
from datetime import datetime
from src.pipeline import ETLPipeline
from src.config import get_settings
from src.database.db import DatabaseManager
from src.database.models import RawData, NormalizedData, IngestionStatus
from src.models.schemas import DataSourceType


@pytest.fixture
def pipeline():
    """Create ETL pipeline instance."""
    settings = get_settings()
    pipeline = ETLPipeline(settings)
    pipeline.setup()
    yield pipeline
    pipeline.close()


@pytest.fixture
def db_session(pipeline):
    """Get database session."""
    with pipeline.db_manager.get_session() as session:
        yield session


class TestETLPipeline:
    """Test ETL pipeline integration."""
    
    def test_pipeline_setup(self, pipeline):
        """Test pipeline initialization."""
        assert pipeline is not None
        assert pipeline.batch_id is not None
        assert pipeline.db_manager is not None
        assert pipeline.api_connector is not None
        assert pipeline.csv_connector is not None
    
    def test_database_connection(self, pipeline):
        """Test database connectivity."""
        assert pipeline.db_manager.health_check()
    
    def test_raw_data_storage(self, db_session, pipeline):
        """Test storing raw data."""
        test_records = [
            {"id": "1", "name": "John Doe", "email": "john@example.com"},
            {"id": "2", "name": "Jane Smith", "email": "jane@example.com"}
        ]
        
        # Store raw data
        count = pipeline._store_raw_data(test_records, DataSourceType.CSV)
        
        assert count == 2
        
        # Verify data was stored
        stored_count = db_session.query(RawData).filter(
            RawData.ingestion_batch_id == pipeline.batch_id
        ).count()
        
        assert stored_count == 2
    
    def test_deduplication(self, db_session, pipeline):
        """Test duplicate detection."""
        test_record = {"id": "1", "name": "John Doe", "email": "john@example.com"}
        
        # Store same record twice
        pipeline._store_raw_data([test_record], DataSourceType.API)
        count1 = db_session.query(RawData).count()
        
        pipeline._store_raw_data([test_record], DataSourceType.API)
        count2 = db_session.query(RawData).count()
        
        # Should not increase due to deduplication
        assert count1 == count2
    
    def test_data_normalization(self, db_session, pipeline):
        """Test data normalization and validation."""
        test_records = [
            {
                "id": "1",
                "name": "john doe",  # lowercase, should be normalized
                "email": "JOHN@EXAMPLE.COM",  # uppercase, should be normalized
                "city": "New York",
                "country": "USA"
            }
        ]
        
        pipeline._normalize_and_store(test_records, DataSourceType.CSV)
        
        # Verify normalized data
        record = db_session.query(NormalizedData).first()
        
        assert record is not None
        assert record.name == "John Doe"  # title case
        assert record.email == "john@example.com"  # lowercase
        assert record.city == "New York"
    
    def test_incremental_state_tracking(self, db_session, pipeline):
        """Test incremental ingestion state."""
        test_records = [
            {"id": "1", "name": "John", "created_at": "2024-01-15T10:00:00Z"}
        ]
        
        # Update state
        pipeline._update_incremental_state(DataSourceType.API, test_records)
        
        # Verify state was updated
        from src.database.models import IncrementalState
        state = db_session.query(IncrementalState).filter(
            IncrementalState.source_type == DataSourceType.API.value
        ).first()
        
        assert state is not None
        assert state.last_processed_timestamp is not None
    
    def test_ingestion_status_tracking(self, db_session, pipeline):
        """Test ingestion status recording."""
        pipeline._update_status_record(
            total=10,
            processed=10,
            failed=0,
            status="completed"
        )
        
        status = db_session.query(IngestionStatus).filter(
            IngestionStatus.batch_id == pipeline.batch_id
        ).first()
        
        assert status is not None
        assert status.total_records == 10
        assert status.successfully_processed == 10
        assert status.status == "completed"
    
    def test_data_validation_failure(self, pipeline):
        """Test handling of invalid data."""
        from pydantic import ValidationError
        from src.models.schemas import NormalizedDataModel
        
        # Invalid email should raise validation error
        with pytest.raises(ValidationError):
            NormalizedDataModel(
                id="1",
                name="John Doe",
                email="invalid_email",
                source_type=DataSourceType.API,
                source_id="api_001"
            )
    
    def test_csv_connector_with_invalid_file(self, pipeline):
        """Test CSV connector error handling."""
        from src.connectors.csv_connector import CSVConnector
        
        with pytest.raises(FileNotFoundError):
            CSVConnector("/nonexistent/path/file.csv")
    
    def test_empty_data_handling(self, pipeline):
        """Test handling of empty data."""
        empty_records = []
        
        count = pipeline._store_raw_data(empty_records, DataSourceType.API)
        
        assert count == 0
