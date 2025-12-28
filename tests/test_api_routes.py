"""Tests for updated API routes with clean architecture."""
import pytest
import json
from datetime import datetime
from unittest.mock import Mock, patch, MagicMock
from fastapi.testclient import TestClient

from src.main import app
from src.database.models import NormalizedData, IngestionStatus

# Test client
client = TestClient(app)


class TestRootEndpoint:
    """Test root endpoint."""
    
    def test_root_endpoint(self):
        """Test root endpoint returns API info."""
        response = client.get("/")
        
        assert response.status_code == 200
        data = response.json()
        assert "name" in data
        assert data["name"] == "ETL Pipeline API"
        assert "endpoints" in data
        assert "health" in data["endpoints"]


class TestDataEndpoint:
    """Test /data endpoint with new architecture."""
    
    @patch('src.api.data.DatabaseManager')
    def test_get_data_basic(self, mock_db_manager):
        """Test basic data retrieval."""
        # Setup mock
        mock_session = MagicMock()
        mock_query = MagicMock()
        
        mock_record = Mock()
        mock_record.id = 1
        mock_record.name = "John Doe"
        mock_record.email = "john@example.com"
        mock_record.phone = "123-456-7890"
        mock_record.address = "123 Main St"
        mock_record.city = "New York"
        mock_record.state = "NY"
        mock_record.country = "USA"
        mock_record.postal_code = "10001"
        mock_record.organization = "Acme Corp"
        mock_record.source_type = "api"
        mock_record.source_id = "api_001"
        mock_record.created_at = datetime.utcnow()
        mock_record.updated_at = datetime.utcnow()
        
        mock_query.count.return_value = 1
        mock_query.offset.return_value.limit.return_value.all.return_value = [mock_record]
        mock_session.query.return_value = mock_query
        
        with patch('src.api.dependencies.get_db_manager') as mock_get_db:
            mock_db = Mock()
            mock_db.get_session.return_value.__enter__ = lambda s: mock_session
            mock_db.get_session.return_value.__exit__ = lambda s, *args: None
            mock_get_db.return_value = mock_db
            
            response = client.get("/data?page=1&page_size=10")
            
            assert response.status_code == 200
            data = response.json()
            assert "data" in data
            assert "pagination" in data
            assert data["pagination"]["page"] == 1
    
    @patch('src.api.data.DatabaseManager')
    def test_get_data_with_filters(self, mock_db_manager):
        """Test data retrieval with filters."""
        mock_session = MagicMock()
        mock_query = MagicMock()
        
        mock_query.count.return_value = 0
        mock_query.offset.return_value.limit.return_value.all.return_value = []
        mock_session.query.return_value = mock_query
        
        with patch('src.api.dependencies.get_db_manager') as mock_get_db:
            mock_db = Mock()
            mock_db.get_session.return_value.__enter__ = lambda s: mock_session
            mock_db.get_session.return_value.__exit__ = lambda s, *args: None
            mock_get_db.return_value = mock_db
            
            response = client.get(
                "/data?source_type=api&email=test@example.com&city=NYC"
            )
            
            assert response.status_code == 200
            data = response.json()
            assert data["filters"]["source_type"] == "api"
            assert data["filters"]["email"] == "test@example.com"
            assert data["filters"]["city"] == "NYC"


class TestHealthEndpoint:
    """Test /health endpoint."""
    
    @patch('src.api.dependencies.get_db_manager')
    def test_health_check_healthy(self, mock_get_db):
        """Test health check when system is healthy."""
        mock_db = Mock()
        mock_db.health_check.return_value = True
        
        mock_session = MagicMock()
        mock_last_run = Mock()
        mock_last_run.start_time = datetime.utcnow()
        mock_last_run.status = "success"
        mock_last_run.successfully_processed = 100
        
        mock_session.query.return_value.order_by.return_value.first.return_value = mock_last_run
        
        mock_db.get_session.return_value.__enter__ = lambda s: mock_session
        mock_db.get_session.return_value.__exit__ = lambda s, *args: None
        
        mock_get_db.return_value = mock_db
        
        response = client.get("/health")
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert data["database"]["connected"] is True
    
    @patch('src.api.dependencies.get_db_manager')
    def test_health_check_unhealthy(self, mock_get_db):
        """Test health check when database is unavailable."""
        mock_db = Mock()
        mock_db.health_check.side_effect = Exception("Connection failed")
        
        mock_get_db.return_value = mock_db
        
        response = client.get("/health")
        
        assert response.status_code == 503
        data = response.json()
        assert data["status"] == "unhealthy"


class TestStatsEndpoint:
    """Test /stats endpoint."""
    
    @patch('src.api.dependencies.get_db_manager')
    @patch('src.services.stats_service.StatsService')
    def test_get_overall_stats(self, mock_stats_service_class, mock_get_db):
        """Test retrieving overall ETL statistics."""
        # Create mock ETL stats
        mock_etl_stats = Mock()
        mock_etl_stats.total_records = 1000
        mock_etl_stats.total_batches = 10
        mock_etl_stats.successful_batches = 9
        mock_etl_stats.failed_batches = 1
        mock_etl_stats.success_rate = 90.0
        mock_etl_stats.total_duration_seconds = 120.0
        mock_etl_stats.avg_processing_time = 12.0
        mock_etl_stats.records_by_source = {"api": 600, "csv": 400}
        mock_etl_stats.last_run_time = datetime.utcnow()
        mock_etl_stats.last_run_status = "success"
        
        mock_stats_service = Mock()
        mock_stats_service.get_etl_stats.return_value = mock_etl_stats
        mock_stats_service_class.return_value = mock_stats_service
        
        mock_db = Mock()
        mock_session = MagicMock()
        mock_db.get_session.return_value.__enter__ = lambda s: mock_session
        mock_db.get_session.return_value.__exit__ = lambda s, *args: None
        mock_get_db.return_value = mock_db
        
        response = client.get("/stats?days=30")
        
        assert response.status_code == 200
        data = response.json()
        assert data["data"]["total_records"] == 1000
        assert data["data"]["successful_batches"] == 9
        assert data["data"]["success_rate_percent"] == 90.0
    
    @patch('src.api.dependencies.get_db_manager')
    @patch('src.services.stats_service.StatsService')
    def test_get_source_stats(self, mock_stats_service_class, mock_get_db):
        """Test retrieving statistics for a specific source."""
        mock_source_stats = {
            "source_type": "api",
            "total_records": 600,
            "successful_ingestions": 8,
            "failed_ingestions": 0,
            "last_ingestion_time": datetime.utcnow(),
            "last_ingestion_status": "success",
            "avg_records_per_batch": 75.0
        }
        
        mock_stats_service = Mock()
        mock_stats_service.get_source_stats.return_value = mock_source_stats
        mock_stats_service_class.return_value = mock_stats_service
        
        mock_db = Mock()
        mock_session = MagicMock()
        mock_db.get_session.return_value.__enter__ = lambda s: mock_session
        mock_db.get_session.return_value.__exit__ = lambda s, *args: None
        mock_get_db.return_value = mock_db
        
        response = client.get("/stats/by-source/api")
        
        assert response.status_code == 200
        data = response.json()
        assert data["data"]["source_type"] == "api"
        assert data["data"]["total_records"] == 600
    
    @patch('src.api.dependencies.get_db_manager')
    @patch('src.services.stats_service.StatsService')
    def test_get_checkpoint_stats(self, mock_stats_service_class, mock_get_db):
        """Test retrieving checkpoint statistics."""
        mock_checkpoint_stats = {
            "total_checkpoints": 50,
            "pending": 5,
            "in_progress": 2,
            "completed": 40,
            "failed": 3,
            "completion_rate": 80.0
        }
        
        mock_stats_service = Mock()
        mock_stats_service.get_checkpoint_stats.return_value = mock_checkpoint_stats
        mock_stats_service_class.return_value = mock_stats_service
        
        mock_db = Mock()
        mock_session = MagicMock()
        mock_db.get_session.return_value.__enter__ = lambda s: mock_session
        mock_db.get_session.return_value.__exit__ = lambda s, *args: None
        mock_get_db.return_value = mock_db
        
        response = client.get("/stats/checkpoints")
        
        assert response.status_code == 200
        data = response.json()
        assert data["data"]["total_checkpoints"] == 50
        assert data["data"]["completion_rate"] == 80.0
    
    @patch('src.api.dependencies.get_db_manager')
    @patch('src.services.stats_service.StatsService')
    def test_get_daily_stats(self, mock_stats_service_class, mock_get_db):
        """Test retrieving daily statistics."""
        mock_daily_stats = {
            "2024-01-01": {
                "total_records": 100,
                "batches": 1,
                "successful": 1,
                "failed": 0,
                "total_duration": 10.0
            }
        }
        
        mock_stats_service = Mock()
        mock_stats_service.get_daily_stats.return_value = mock_daily_stats
        mock_stats_service_class.return_value = mock_stats_service
        
        mock_db = Mock()
        mock_session = MagicMock()
        mock_db.get_session.return_value.__enter__ = lambda s: mock_session
        mock_db.get_session.return_value.__exit__ = lambda s, *args: None
        mock_get_db.return_value = mock_db
        
        response = client.get("/stats/daily?days=7")
        
        assert response.status_code == 200
        data = response.json()
        assert "2024-01-01" in data["data"]


class TestRequestIDTracking:
    """Test request ID tracking across all endpoints."""
    
    @patch('src.api.dependencies.get_db_manager')
    def test_request_id_in_response(self, mock_get_db):
        """Test that request ID is included in response."""
        mock_db = Mock()
        mock_db.health_check.return_value = True
        
        mock_session = MagicMock()
        mock_session.query.return_value.order_by.return_value.first.return_value = None
        mock_db.get_session.return_value.__enter__ = lambda s: mock_session
        mock_db.get_session.return_value.__exit__ = lambda s, *args: None
        
        mock_get_db.return_value = mock_db
        
        response = client.get("/health")
        
        assert response.status_code == 200
        assert "X-Request-ID" in response.headers
        assert len(response.headers["X-Request-ID"]) == 36  # UUID length
        
        data = response.json()
        assert "request_id" in data


class TestResponseTimeTracking:
    """Test response time tracking."""
    
    @patch('src.api.dependencies.get_db_manager')
    def test_response_time_in_headers(self, mock_get_db):
        """Test that response time is included in headers."""
        mock_db = Mock()
        mock_db.health_check.return_value = True
        
        mock_session = MagicMock()
        mock_session.query.return_value.order_by.return_value.first.return_value = None
        mock_db.get_session.return_value.__enter__ = lambda s: mock_session
        mock_db.get_session.return_value.__exit__ = lambda s, *args: None
        
        mock_get_db.return_value = mock_db
        
        response = client.get("/health")
        
        assert response.status_code == 200
        assert "X-Response-Time-MS" in response.headers
        latency = int(response.headers["X-Response-Time-MS"])
        assert latency >= 0
