"""Tests for stats service."""
import pytest
from datetime import datetime, timedelta
from unittest.mock import Mock, patch

from src.services.stats_service import StatsService
from src.schemas.models import ETLStatsModel


class TestStatsService:
    """Test statistics service functionality."""
    
    @pytest.fixture
    def mock_session(self):
        """Create a mock database session."""
        return Mock()
    
    @pytest.fixture
    def service(self, mock_session):
        """Create a StatsService instance."""
        return StatsService(mock_session)
    
    def test_get_etl_stats_basic(self, service, mock_session):
        """Test retrieving basic ETL statistics."""
        # Create mock ingestion status records
        status1 = Mock()
        status1.successfully_processed = 100
        status1.status = "success"
        status1.start_time = datetime.utcnow()
        status1.end_time = datetime.utcnow() + timedelta(seconds=10)
        status1.duration_seconds = 10.0
        
        status2 = Mock()
        status2.successfully_processed = 50
        status2.status = "success"
        status2.start_time = datetime.utcnow()
        status2.end_time = datetime.utcnow() + timedelta(seconds=5)
        status2.duration_seconds = 5.0
        
        mock_session.query.return_value.filter.return_value.all.return_value = [status1, status2]
        
        with patch.object(service, '_get_records_by_source') as mock_get_source:
            mock_get_source.return_value = {"api": 100, "csv": 50}
            
            stats = service.get_etl_stats(days=30)
            
            assert stats.total_records == 150
            assert stats.total_batches == 2
            assert stats.successful_batches == 2
            assert stats.failed_batches == 0
            assert stats.success_rate == 100.0
            assert stats.total_duration_seconds == 15.0
    
    def test_get_etl_stats_with_failures(self, service, mock_session):
        """Test ETL statistics with failed batches."""
        status1 = Mock()
        status1.successfully_processed = 100
        status1.status = "success"
        status1.duration_seconds = 10.0
        status1.start_time = datetime.utcnow()
        status1.end_time = datetime.utcnow()
        
        status2 = Mock()
        status2.successfully_processed = 0
        status2.status = "failed"
        status2.duration_seconds = 5.0
        status2.start_time = datetime.utcnow()
        status2.end_time = datetime.utcnow()
        
        mock_session.query.return_value.filter.return_value.all.return_value = [status1, status2]
        
        with patch.object(service, '_get_records_by_source') as mock_get_source:
            mock_get_source.return_value = {"api": 100}
            
            stats = service.get_etl_stats(days=30)
            
            assert stats.total_records == 100
            assert stats.total_batches == 2
            assert stats.successful_batches == 1
            assert stats.failed_batches == 1
            assert stats.success_rate == 50.0
    
    def test_get_source_stats(self, service, mock_session):
        """Test statistics for a specific source."""
        # Mock the query results
        count_result = 150
        mock_session.query.return_value.filter.return_value.scalar.return_value = count_result
        
        status1 = Mock()
        status1.status = "success"
        status1.end_time = datetime.utcnow()
        status1.successfully_processed = 100
        
        status2 = Mock()
        status2.status = "success"
        status2.end_time = datetime.utcnow()
        status2.successfully_processed = 50
        
        mock_session.query.return_value.filter.return_value.order_by.return_value.limit.return_value.all.return_value = [status1, status2]
        
        stats = service.get_source_stats("api")
        
        assert stats["source_type"] == "api"
        assert stats["total_records"] == 150
        assert stats["successful_ingestions"] == 2
        assert "last_ingestion_time" in stats
    
    def test_get_checkpoint_stats(self, service, mock_session):
        """Test checkpoint statistics."""
        # Mock the count queries
        mock_session.query.return_value.scalar.return_value = 10
        
        stats = service.get_checkpoint_stats()
        
        assert "total_checkpoints" in stats
        assert "pending" in stats
        assert "in_progress" in stats
        assert "completed" in stats
        assert "failed" in stats
        assert "completion_rate" in stats
    
    def test_get_daily_stats(self, service, mock_session):
        """Test daily breakdown statistics."""
        today = datetime.utcnow()
        yesterday = today - timedelta(days=1)
        
        status1 = Mock()
        status1.start_time = today
        status1.successfully_processed = 100
        status1.status = "success"
        status1.duration_seconds = 10.0
        
        status2 = Mock()
        status2.start_time = yesterday
        status2.successfully_processed = 50
        status2.status = "success"
        status2.duration_seconds = 5.0
        
        mock_session.query.return_value.filter.return_value.all.return_value = [status1, status2]
        
        daily_stats = service.get_daily_stats(days=7)
        
        assert len(daily_stats) == 2
        today_key = today.date().isoformat()
        assert today_key in daily_stats
        assert daily_stats[today_key]["total_records"] == 100
        assert daily_stats[today_key]["batches"] == 1
        assert daily_stats[today_key]["successful"] == 1
    
    def test_get_records_by_source(self, service, mock_session):
        """Test getting record count by source."""
        since = datetime.utcnow() - timedelta(days=30)
        
        # Mock the group_by query
        mock_result = [("api", 100), ("csv", 50), ("json_api", 25)]
        mock_session.query.return_value.filter.return_value.group_by.return_value.all.return_value = mock_result
        
        records_by_source = service._get_records_by_source(since)
        
        assert records_by_source == {"api": 100, "csv": 50, "json_api": 25}
    
    def test_get_records_by_source_empty(self, service, mock_session):
        """Test getting record count when no records exist."""
        since = datetime.utcnow() - timedelta(days=30)
        
        mock_session.query.return_value.filter.return_value.group_by.return_value.all.return_value = []
        
        records_by_source = service._get_records_by_source(since)
        
        assert records_by_source == {}
    
    def test_success_rate_calculation(self, service, mock_session):
        """Test success rate calculation."""
        # Create 3 successful and 1 failed status
        statuses = [Mock() for _ in range(4)]
        for i in range(3):
            statuses[i].status = "success"
            statuses[i].successfully_processed = 100
            statuses[i].duration_seconds = 10.0
            statuses[i].start_time = datetime.utcnow()
            statuses[i].end_time = datetime.utcnow()
        
        statuses[3].status = "failed"
        statuses[3].successfully_processed = 0
        statuses[3].duration_seconds = 5.0
        statuses[3].start_time = datetime.utcnow()
        statuses[3].end_time = datetime.utcnow()
        
        mock_session.query.return_value.filter.return_value.all.return_value = statuses
        
        with patch.object(service, '_get_records_by_source') as mock_get_source:
            mock_get_source.return_value = {"api": 300}
            
            stats = service.get_etl_stats(days=30)
            
            # 3 successful out of 4 = 75%
            assert stats.success_rate == 75.0


class TestStatsCalculation:
    """Test statistics calculation accuracy."""
    
    @pytest.fixture
    def mock_session(self):
        """Create a mock database session."""
        return Mock()
    
    @pytest.fixture
    def service(self, mock_session):
        """Create a StatsService instance."""
        return StatsService(mock_session)
    
    def test_avg_processing_time_calculation(self, service, mock_session):
        """Test average processing time calculation."""
        status1 = Mock()
        status1.successfully_processed = 100
        status1.duration_seconds = 10.0
        status1.status = "success"
        status1.start_time = datetime.utcnow()
        status1.end_time = datetime.utcnow()
        
        status2 = Mock()
        status2.successfully_processed = 100
        status2.duration_seconds = 20.0
        status2.status = "success"
        status2.start_time = datetime.utcnow()
        status2.end_time = datetime.utcnow()
        
        mock_session.query.return_value.filter.return_value.all.return_value = [status1, status2]
        
        with patch.object(service, '_get_records_by_source') as mock_get_source:
            mock_get_source.return_value = {"api": 200}
            
            stats = service.get_etl_stats(days=30)
            
            # Average of 10 and 20 = 15
            assert stats.avg_processing_time == 15.0
            assert stats.total_duration_seconds == 30.0
    
    def test_stats_with_no_durations(self, service, mock_session):
        """Test stats when no duration data available."""
        status1 = Mock()
        status1.successfully_processed = 100
        status1.duration_seconds = None
        status1.status = "success"
        status1.start_time = datetime.utcnow()
        status1.end_time = datetime.utcnow()
        
        mock_session.query.return_value.filter.return_value.all.return_value = [status1]
        
        with patch.object(service, '_get_records_by_source') as mock_get_source:
            mock_get_source.return_value = {"api": 100}
            
            stats = service.get_etl_stats(days=30)
            
            assert stats.total_duration_seconds == 0
            assert stats.avg_processing_time == 0
