"""API connector for fetching data from external API."""
import requests
import logging
import time
from typing import List, Dict, Any, Optional
from datetime import datetime
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
import hashlib
import json

logger = logging.getLogger(__name__)


class APIConnector:
    """Fetches data from API with authentication and retry logic."""
    
    def __init__(
        self,
        base_url: str,
        api_key: str,
        timeout: int = 30,
        max_retries: int = 3,
        retry_delay: int = 5
    ):
        """Initialize API connector."""
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.timeout = timeout
        self.max_retries = max_retries
        self.retry_delay = retry_delay
        self.session = self._create_session()
    
    def _create_session(self) -> requests.Session:
        """Create requests session with retry strategy."""
        session = requests.Session()
        
        retry_strategy = Retry(
            total=self.max_retries,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["HEAD", "GET", "OPTIONS"],
            backoff_factor=self.retry_delay
        )
        
        adapter = HTTPAdapter(max_retries=retry_strategy)
        session.mount("http://", adapter)
        session.mount("https://", adapter)
        
        # Add authentication header
        session.headers.update({
            "Authorization": f"Bearer {self.api_key}",
            "Accept": "application/json",
            "Content-Type": "application/json",
            "User-Agent": "ETL-Pipeline/1.0"
        })
        
        return session
    
    def fetch_data(
        self,
        endpoint: str,
        params: Optional[Dict[str, Any]] = None,
        since: Optional[datetime] = None
    ) -> List[Dict[str, Any]]:
        """
        Fetch data from API endpoint.
        
        Args:
            endpoint: API endpoint path
            params: Query parameters
            since: Fetch data updated since this timestamp (for incremental)
        
        Returns:
            List of data records
        """
        if params is None:
            params = {}
        
        # Add incremental parameter if provided
        if since:
            params["since"] = since.isoformat()
        
        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        all_records = []
        
        try:
            logger.info(f"Fetching data from {url} with params {params}")
            
            page = 1
            while True:
                params["page"] = page
                params["limit"] = 100  # Adjust based on API limits
                
                response = self.session.get(
                    url,
                    params=params,
                    timeout=self.timeout
                )
                response.raise_for_status()
                
                data = response.json()
                
                # Extract records based on API response structure
                records = self._extract_records(data)
                
                if not records:
                    break
                
                all_records.extend(records)
                logger.info(f"Fetched {len(records)} records from page {page}")
                
                # Check if there's a next page
                if not self._has_next_page(data):
                    break
                
                page += 1
        
        except requests.exceptions.RequestException as e:
            logger.error(f"API request failed: {e}")
            raise
        
        logger.info(f"Total records fetched: {len(all_records)}")
        return all_records
    
    def _extract_records(self, response_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Extract records from API response.
        
        Customize this based on your API response structure.
        Common patterns: response_data['data'], response_data['items'], response_data['results']
        """
        if isinstance(response_data, dict):
            # Try common data fields
            for key in ["data", "items", "results", "records"]:
                if key in response_data and isinstance(response_data[key], list):
                    return response_data[key]
        
        if isinstance(response_data, list):
            return response_data
        
        logger.warning(f"Could not extract records from response: {type(response_data)}")
        return []
    
    def _has_next_page(self, response_data: Dict[str, Any]) -> bool:
        """Check if API response indicates more pages available."""
        if isinstance(response_data, dict):
            pagination = response_data.get("pagination", {})
            if isinstance(pagination, dict):
                return pagination.get("has_next", False)
        return False
    
    def test_connection(self) -> bool:
        """Test API connection and authentication."""
        try:
            response = self.session.get(
                f"{self.base_url}/health",
                timeout=self.timeout
            )
            response.raise_for_status()
            logger.info("API connection test successful")
            return True
        except Exception as e:
            logger.error(f"API connection test failed: {e}")
            return False
    
    def close(self):
        """Close session."""
        self.session.close()


def calculate_record_hash(record: Dict[str, Any]) -> str:
    """Calculate SHA-256 hash of a record for deduplication."""
    record_json = json.dumps(record, sort_keys=True, default=str)
    return hashlib.sha256(record_json.encode()).hexdigest()
