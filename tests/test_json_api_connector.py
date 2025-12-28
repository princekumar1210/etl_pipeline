"""Tests for JSON API connector."""
import pytest
import json
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime, timedelta

from src.ingestion.json_api_connector import JSONAPIConnector, calculate_record_hash


class TestJSONAPIConnector:
    """Test JSON API connector functionality."""
    
    @pytest.fixture
    def connector(self):
        """Create a JSONAPIConnector instance."""
        return JSONAPIConnector(
            base_url="https://api.example.com",
            api_key="test_key",
            timeout=10,
            max_retries=2
        )
    
    def test_connector_initialization(self, connector):
        """Test connector initialization."""
        assert connector.base_url == "https://api.example.com"
        assert connector.api_key == "test_key"
        assert connector.timeout == 10
        assert connector.max_retries == 2
        assert connector.session is not None
    
    @patch('src.ingestion.json_api_connector.requests.Session.get')
    def test_fetch_data_success(self, mock_get, connector):
        """Test successful data fetching."""
        mock_response = Mock()
        mock_response.json.return_value = {
            "data": [
                {"id": "1", "name": "John", "email": "john@example.com"},
                {"id": "2", "name": "Jane", "email": "jane@example.com"}
            ],
            "pagination": {"has_next": False}
        }
        mock_response.raise_for_status = Mock()
        mock_get.return_value = mock_response
        
        records = connector.fetch_data("/users")
        
        assert len(records) == 2
        assert records[0]["id"] == "1"
        assert records[0]["name"] == "John"
    
    @patch('src.ingestion.json_api_connector.requests.Session.get')
    def test_fetch_data_with_pagination(self, mock_get, connector):
        """Test fetching data with pagination."""
        # First page
        page1_response = Mock()
        page1_response.json.return_value = {
            "data": [
                {"id": "1", "name": "User1"},
                {"id": "2", "name": "User2"}
            ],
            "pagination": {"has_next": True}
        }
        page1_response.raise_for_status = Mock()
        
        # Second page
        page2_response = Mock()
        page2_response.json.return_value = {
            "data": [
                {"id": "3", "name": "User3"}
            ],
            "pagination": {"has_next": False}
        }
        page2_response.raise_for_status = Mock()
        
        mock_get.side_effect = [page1_response, page2_response]
        
        records = connector.fetch_data("/users")
        
        assert len(records) == 3
        assert mock_get.call_count == 2
    
    @patch('src.ingestion.json_api_connector.requests.Session.get')
    def test_fetch_data_with_since_filter(self, mock_get, connector):
        """Test fetching data with timestamp filter."""
        mock_response = Mock()
        mock_response.json.return_value = {
            "data": [],
            "pagination": {"has_next": False}
        }
        mock_response.raise_for_status = Mock()
        mock_get.return_value = mock_response
        
        since = datetime.utcnow() - timedelta(days=1)
        records = connector.fetch_data("/users", since=since)
        
        # Check that since parameter was passed
        call_args = mock_get.call_args
        assert "since" in call_args[1]["params"]
    
    def test_extract_records_from_dict(self, connector):
        """Test extracting records from different response structures."""
        # Test with 'data' key
        response = {
            "data": [{"id": "1"}, {"id": "2"}],
            "meta": {}
        }
        records = connector._extract_records(response)
        assert len(records) == 2
        
        # Test with 'items' key
        response = {"items": [{"id": "3"}]}
        records = connector._extract_records(response)
        assert len(records) == 1
        
        # Test with 'results' key
        response = {"results": [{"id": "4"}, {"id": "5"}]}
        records = connector._extract_records(response)
        assert len(records) == 2
    
    def test_extract_records_from_list(self, connector):
        """Test extracting records when response is a list."""
        response = [{"id": "1"}, {"id": "2"}]
        records = connector._extract_records(response)
        assert len(records) == 2
        assert records[0]["id"] == "1"
    
    def test_has_next_page(self, connector):
        """Test pagination detection."""
        # With pagination
        response = {"pagination": {"has_next": True}}
        assert connector._has_next_page(response) is True
        
        # Without more pages
        response = {"pagination": {"has_next": False}}
        assert connector._has_next_page(response) is False
        
        # No pagination info
        response = {}
        assert connector._has_next_page(response) is False
    
    @patch('src.ingestion.json_api_connector.requests.Session.get')
    def test_test_connection_success(self, mock_get, connector):
        """Test successful connection test."""
        mock_response = Mock()
        mock_response.raise_for_status = Mock()
        mock_get.return_value = mock_response
        
        result = connector.test_connection()
        assert result is True
    
    @patch('src.ingestion.json_api_connector.requests.Session.get')
    def test_test_connection_failure(self, mock_get, connector):
        """Test failed connection test."""
        mock_get.side_effect = Exception("Connection failed")
        
        result = connector.test_connection()
        assert result is False
    
    def test_close_session(self, connector):
        """Test closing session."""
        with patch.object(connector.session, 'close') as mock_close:
            connector.close()
            mock_close.assert_called_once()


class TestRecordHash:
    """Test record hashing functionality."""
    
    def test_calculate_record_hash(self):
        """Test hash calculation."""
        record = {
            "id": "1",
            "name": "John",
            "email": "john@example.com"
        }
        
        hash1 = calculate_record_hash(record)
        hash2 = calculate_record_hash(record)
        
        # Same record should produce same hash
        assert hash1 == hash2
        assert len(hash1) == 64  # SHA256 hex length
    
    def test_hash_different_for_different_records(self):
        """Test that different records produce different hashes."""
        record1 = {"id": "1", "name": "John"}
        record2 = {"id": "2", "name": "Jane"}
        
        hash1 = calculate_record_hash(record1)
        hash2 = calculate_record_hash(record2)
        
        assert hash1 != hash2
    
    def test_hash_order_independent(self):
        """Test that field order doesn't affect hash."""
        record1 = {"id": "1", "name": "John", "email": "john@example.com"}
        record2 = {"email": "john@example.com", "name": "John", "id": "1"}
        
        hash1 = calculate_record_hash(record1)
        hash2 = calculate_record_hash(record2)
        
        assert hash1 == hash2
