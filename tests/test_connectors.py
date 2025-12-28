"""Tests for data connectors."""
import pytest
from pathlib import Path
from src.connectors.csv_connector import CSVConnector, calculate_record_hash


class TestCSVConnector:
    """Test CSV connector functionality."""
    
    @pytest.fixture
    def sample_csv(self, tmp_path):
        """Create a sample CSV file for testing."""
        csv_file = tmp_path / "test.csv"
        csv_file.write_text(
            "id,name,email\n"
            "1,John Doe,john@example.com\n"
            "2,Jane Smith,jane@example.com\n"
        )
        return str(csv_file)
    
    def test_csv_connector_init(self, sample_csv):
        """Test CSV connector initialization."""
        connector = CSVConnector(sample_csv)
        assert connector.file_path.exists()
    
    def test_csv_connector_read(self, sample_csv):
        """Test reading CSV data."""
        connector = CSVConnector(sample_csv)
        data = connector.read_data()
        
        assert len(data) == 2
        assert data[0]["name"] == "John Doe"
        assert data[1]["email"] == "jane@example.com"
    
    def test_csv_connector_file_not_found(self):
        """Test error handling for missing file."""
        with pytest.raises(FileNotFoundError):
            CSVConnector("nonexistent.csv")
    
    def test_record_hash(self):
        """Test record hash calculation."""
        record1 = {"id": 1, "name": "John"}
        record2 = {"id": 1, "name": "John"}
        record3 = {"id": 2, "name": "Jane"}
        
        hash1 = calculate_record_hash(record1)
        hash2 = calculate_record_hash(record2)
        hash3 = calculate_record_hash(record3)
        
        assert hash1 == hash2
        assert hash1 != hash3
        assert len(hash1) == 64  # SHA256 hex length
