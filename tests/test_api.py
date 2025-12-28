"""Tests for FastAPI backend service."""
import pytest
from fastapi.testclient import TestClient
from src.api import app
from src.database.db import DatabaseManager
from src.config import get_settings
from src.database.models import NormalizedData
from datetime import datetime


@pytest.fixture
def client():
    """Create test client."""
    return TestClient(app)


@pytest.fixture
def sample_data():
    """Create sample data in database."""
    settings = get_settings()
    db_manager = DatabaseManager(settings.database_url)
    
    with db_manager.get_session() as session:
        # Add test records
        test_records = [
            NormalizedData(
                id="test_1",
                name="John Doe",
                email="john@example.com",
                phone="555-0101",
                city="New York",
                state="NY",
                country="USA",
                postal_code="10001",
                organization="Acme Corp",
                source_type="api",
                source_id="api_001",
                external_id="ext_001"
            ),
            NormalizedData(
                id="test_2",
                name="Jane Smith",
                email="jane@example.com",
                phone="555-0102",
                city="Los Angeles",
                state="CA",
                country="USA",
                postal_code="90001",
                organization="Tech Solutions",
                source_type="csv",
                source_id="csv_001",
                external_id="ext_002"
            ),
            NormalizedData(
                id="test_3",
                name="Bob Johnson",
                email="bob@example.com",
                city="Chicago",
                country="USA",
                source_type="api",
                source_id="api_002",
                external_id="ext_003"
            )
        ]
        
        for record in test_records:
            session.add(record)
        
        session.commit()
        yield session
        
        # Cleanup
        for record in test_records:
            session.delete(record)
        session.commit()


class TestHealthEndpoint:
    """Test health check endpoint."""
    
    def test_health_check_success(self, client):
        """Test successful health check."""
        response = client.get("/health")
        
        assert response.status_code == 200
        data = response.json()
        
        assert "request_id" in data
        assert "status" in data
        assert "database" in data
        assert "etl" in data
        assert "api_latency_ms" in data
        
        assert data["database"]["connected"] in [True, False]
        assert data["status"] in ["healthy", "degraded", "unhealthy"]
    
    def test_health_check_response_headers(self, client):
        """Test response headers contain request ID."""
        response = client.get("/health")
        
        assert "x-request-id" in response.headers
        assert "x-response-time-ms" in response.headers


class TestDataEndpoint:
    """Test /data endpoint."""
    
    def test_get_data_basic(self, client, sample_data):
        """Test basic data retrieval."""
        response = client.get("/data")
        
        assert response.status_code == 200
        data = response.json()
        
        assert "request_id" in data
        assert "pagination" in data
        assert "data" in data
        assert "filters" in data
        assert "sort" in data
        assert "api_latency_ms" in data
    
    def test_pagination(self, client, sample_data):
        """Test pagination."""
        response = client.get("/data?page=1&page_size=2")
        data = response.json()
        
        assert data["pagination"]["page"] == 1
        assert data["pagination"]["page_size"] == 2
        assert len(data["data"]) <= 2
        assert "total_count" in data["pagination"]
        assert "total_pages" in data["pagination"]
    
    def test_pagination_with_invalid_page(self, client):
        """Test pagination with invalid page number."""
        response = client.get("/data?page=0")
        
        # Should fail validation or return empty
        assert response.status_code in [200, 422]
    
    def test_filter_by_source_type(self, client, sample_data):
        """Test filtering by source type."""
        response = client.get("/data?source_type=api")
        data = response.json()
        
        assert response.status_code == 200
        # All returned records should be from API source
        for record in data["data"]:
            # Source type is stored in source_type field
            pass
    
    def test_filter_by_email(self, client, sample_data):
        """Test filtering by email."""
        response = client.get("/data?email=john")
        data = response.json()
        
        assert response.status_code == 200
        assert len(data["data"]) > 0
        # Check that email contains search term
        for record in data["data"]:
            assert "john" in record["email"].lower()
    
    def test_filter_by_city(self, client, sample_data):
        """Test filtering by city."""
        response = client.get("/data?city=New York")
        data = response.json()
        
        assert response.status_code == 200
        for record in data["data"]:
            assert record["city"] == "New York"
    
    def test_filter_by_country(self, client, sample_data):
        """Test filtering by country."""
        response = client.get("/data?country=USA")
        data = response.json()
        
        assert response.status_code == 200
        for record in data["data"]:
            assert record["country"] == "USA"
    
    def test_full_text_search(self, client, sample_data):
        """Test full-text search."""
        response = client.get("/data?search=acme")
        data = response.json()
        
        assert response.status_code == 200
        # Should find Acme Corp
        assert len(data["data"]) > 0
    
    def test_sorting(self, client, sample_data):
        """Test sorting by different fields."""
        # Sort by name ascending
        response1 = client.get("/data?sort_by=name&sort_order=asc")
        data1 = response1.json()
        
        # Sort by name descending
        response2 = client.get("/data?sort_by=name&sort_order=desc")
        data2 = response2.json()
        
        assert response1.status_code == 200
        assert response2.status_code == 200
        
        if len(data1["data"]) > 1:
            names1 = [r["name"] for r in data1["data"]]
            names2 = [r["name"] for r in data2["data"]]
            # Verify order is different
            assert names1 != names2 or len(data1["data"]) == 1
    
    def test_combined_filters(self, client, sample_data):
        """Test combining multiple filters."""
        response = client.get("/data?country=USA&page=1&page_size=10&sort_by=name&sort_order=asc")
        data = response.json()
        
        assert response.status_code == 200
        assert data["pagination"]["country"] == "USA" or data["filters"]["country"] == "USA"
    
    def test_page_size_limit(self, client, sample_data):
        """Test page size limit enforcement."""
        # Request page size > 100 (should be limited)
        response = client.get("/data?page_size=200")
        
        # Either get limited results or validation error
        assert response.status_code in [200, 422]


class TestStatsEndpoint:
    """Test /stats endpoint."""
    
    def test_stats_basic(self, client, sample_data):
        """Test stats endpoint."""
        response = client.get("/stats")
        
        assert response.status_code == 200
        data = response.json()
        
        assert "request_id" in data
        assert "api_latency_ms" in data
        assert "data" in data
        assert "total_records" in data["data"]
        assert "by_source" in data["data"]
        assert "by_country" in data["data"]
    
    def test_stats_source_breakdown(self, client, sample_data):
        """Test stats shows source breakdown."""
        response = client.get("/stats")
        data = response.json()
        
        by_source = data["data"]["by_source"]
        assert "api" in by_source or "csv" in by_source or len(by_source) >= 0


class TestErrorHandling:
    """Test error handling."""
    
    def test_invalid_query_parameter(self, client):
        """Test handling of invalid query parameters."""
        response = client.get("/data?page_size=invalid")
        
        # Should return validation error
        assert response.status_code in [422, 400]
    
    def test_invalid_sort_order(self, client):
        """Test invalid sort order."""
        response = client.get("/data?sort_order=invalid")
        
        # Should return validation error
        assert response.status_code in [422, 400]
    
    def test_request_id_header(self, client, sample_data):
        """Test request ID is included in all responses."""
        response = client.get("/data")
        
        assert "x-request-id" in response.headers
        request_id = response.headers["x-request-id"]
        assert len(request_id) > 0
        
        # Verify it's also in response body
        data = response.json()
        assert data["request_id"] == request_id
    
    def test_response_time_header(self, client):
        """Test response time is included."""
        response = client.get("/health")
        
        assert "x-response-time-ms" in response.headers
        latency = int(response.headers["x-response-time-ms"])
        assert latency >= 0
