"""Connector for JSON API data source."""
import requests
import logging
from typing import List, Dict, Any, Optional
from datetime import datetime
import hashlib
import json

logger = logging.getLogger(__name__)


class JSONAPIConnector:
    """Fetches data from JSON API endpoints."""
    
    def __init__(
        self,
        base_url: str,
        api_key: Optional[str] = None,
        timeout: int = 30,
        max_retries: int = 3,
        retry_delay: int = 5
    ):
        """Initialize JSON API connector."""
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.timeout = timeout
        self.max_retries = max_retries
        self.retry_delay = retry_delay
        self.session = self._create_session()
    
    def _create_session(self) -> requests.Session:
        """Create requests session with retry strategy."""
        session = requests.Session()
        
        from requests.adapters import HTTPAdapter
        from urllib3.util.retry import Retry
        
        retry_strategy = Retry(
            total=self.max_retries,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["HEAD", "GET", "OPTIONS"],
            backoff_factor=self.retry_delay
        )
        
        adapter = HTTPAdapter(max_retries=retry_strategy)
        session.mount("http://", adapter)
        session.mount("https://", adapter)
        
        # Add headers
        session.headers.update({
            "Accept": "application/json",
            "Content-Type": "application/json",
            "User-Agent": "ETL-Pipeline/2.0"
        })
        
        if self.api_key:
            session.headers.update({"Authorization": f"Bearer {self.api_key}"})
        
        return session
    
    def fetch_data(
        self,
        endpoint: str,
        params: Optional[Dict[str, Any]] = None,
        since: Optional[datetime] = None
    ) -> List[Dict[str, Any]]:
        """
        Fetch data from JSON API endpoint.
        
        Args:
            endpoint: API endpoint path
            params: Query parameters
            since: Fetch data updated since timestamp
        
        Returns:
            List of data records
        """
        if params is None:
            params = {}
        
        if since:
            params["since"] = since.isoformat()
        
        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        all_records = []
        
        try:
            logger.info(f"Fetching data from {url} with params {params}")
            
            page = 1
            while True:
                params["page"] = page
                params["limit"] = 100
                
                response = self.session.get(
                    url,
                    params=params,
                    timeout=self.timeout
                )
                response.raise_for_status()
                
                data = response.json()
                
                # Extract records
                records = self._extract_records(data)
                
                if not records:
                    break
                
                all_records.extend(records)
                logger.info(f"Fetched {len(records)} records from page {page}")
                
                if not self._has_next_page(data):
                    break
                
                page += 1
        
        except requests.exceptions.RequestException as e:
            logger.error(f"JSON API request failed: {e}")
            raise
        
        logger.info(f"Total records fetched: {len(all_records)}")
        return all_records
    
    def _extract_records(self, response_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extract records from JSON API response."""
        if isinstance(response_data, dict):
            for key in ["data", "items", "results", "records", "users"]:
                if key in response_data and isinstance(response_data[key], list):
                    return response_data[key]
        
        if isinstance(response_data, list):
            return response_data
        
        logger.warning(f"Could not extract records from response: {type(response_data)}")
        return []
    
    def _has_next_page(self, response_data: Dict[str, Any]) -> bool:
        """Check if more pages available."""
        if isinstance(response_data, dict):
            pagination = response_data.get("pagination", {})
            if isinstance(pagination, dict):
                return pagination.get("has_next", False)
        return False
    
    def test_connection(self) -> bool:
        """Test API connection."""
        try:
            response = self.session.get(
                f"{self.base_url}/health",
                timeout=self.timeout
            )
            response.raise_for_status()
            logger.info("JSON API connection test successful")
            return True
        except Exception as e:
            logger.error(f"JSON API connection test failed: {e}")
            return False
    
    def close(self):
        """Close session."""
        self.session.close()


def calculate_record_hash(record: Dict[str, Any]) -> str:
    """Calculate SHA-256 hash of a record."""
    record_json = json.dumps(record, sort_keys=True, default=str)
    return hashlib.sha256(record_json.encode()).hexdigest()
