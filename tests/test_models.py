"""Tests for data models and validation."""
import pytest
from datetime import datetime
from src.models.schemas import NormalizedDataModel, DataSourceType
from pydantic import ValidationError


class TestNormalizedDataModel:
    """Test data validation and normalization."""
    
    def test_valid_data(self):
        """Test creating valid normalized data."""
        data = NormalizedDataModel(
            id="123",
            name="John Doe",
            email="john@example.com",
            source_type=DataSourceType.API,
            source_id="api_001"
        )
        
        assert data.name == "John Doe"
        assert data.email == "john@example.com"
        assert data.source_type == DataSourceType.API
    
    def test_email_validation(self):
        """Test email format validation."""
        with pytest.raises(ValidationError):
            NormalizedDataModel(
                id="123",
                name="John Doe",
                email="invalid_email",
                source_type=DataSourceType.CSV,
                source_id="csv_001"
            )
    
    def test_email_normalization(self):
        """Test email normalization (lowercase)."""
        data = NormalizedDataModel(
            id="123",
            name="John Doe",
            email="JOHN@EXAMPLE.COM",
            source_type=DataSourceType.API,
            source_id="api_001"
        )
        
        assert data.email == "john@example.com"
    
    def test_name_normalization(self):
        """Test name normalization (title case)."""
        data = NormalizedDataModel(
            id="123",
            name="john doe",
            source_type=DataSourceType.CSV,
            source_id="csv_001"
        )
        
        assert data.name == "John Doe"
    
    def test_empty_name_validation(self):
        """Test empty name validation."""
        with pytest.raises(ValidationError):
            NormalizedDataModel(
                id="123",
                name="",
                source_type=DataSourceType.API,
                source_id="api_001"
            )
    
    def test_optional_fields(self):
        """Test optional field handling."""
        data = NormalizedDataModel(
            id="123",
            name="John Doe",
            source_type=DataSourceType.API,
            source_id="api_001"
        )
        
        assert data.email is None
        assert data.phone is None
        assert data.city is None
    
    def test_postal_code_normalization(self):
        """Test postal code normalization."""
        data = NormalizedDataModel(
            id="123",
            name="John Doe",
            postal_code="90210",
            source_type=DataSourceType.CSV,
            source_id="csv_001"
        )
        
        assert data.postal_code == "90210"
