"""CSV connector for reading data from CSV files."""
import pandas as pd
import logging
from typing import List, Dict, Any, Optional
from pathlib import Path
import hashlib
import json

logger = logging.getLogger(__name__)


class CSVConnector:
    """Reads data from CSV files."""
    
    def __init__(self, file_path: str):
        """Initialize CSV connector."""
        self.file_path = Path(file_path)
        self._validate_file()
    
    def _validate_file(self):
        """Validate CSV file exists and is readable."""
        if not self.file_path.exists():
            raise FileNotFoundError(f"CSV file not found: {self.file_path}")
        
        if not self.file_path.suffix.lower() == ".csv":
            raise ValueError(f"File is not a CSV: {self.file_path}")
        
        logger.info(f"CSV file validated: {self.file_path}")
    
    def read_data(
        self,
        chunksize: Optional[int] = None,
        skip_rows: Optional[int] = None,
        encoding: str = "utf-8"
    ) -> List[Dict[str, Any]]:
        """
        Read data from CSV file.
        
        Args:
            chunksize: Read file in chunks (useful for large files)
            skip_rows: Number of rows to skip from beginning
            encoding: File encoding
        
        Returns:
            List of dictionaries representing rows
        """
        try:
            logger.info(f"Reading CSV file: {self.file_path}")
            
            # Read CSV with type inference
            df = pd.read_csv(
                self.file_path,
                encoding=encoding,
                skiprows=skip_rows,
                dtype_backend='numpy'
            )
            
            # Clean column names
            df.columns = [col.strip().lower() for col in df.columns]
            
            logger.info(f"CSV shape: {df.shape}")
            logger.info(f"Columns: {list(df.columns)}")
            
            # Convert to list of dictionaries
            records = df.where(pd.notna(df), None).to_dict(orient="records")
            
            logger.info(f"Successfully read {len(records)} records from CSV")
            return records
        
        except pd.errors.ParserError as e:
            logger.error(f"CSV parsing error: {e}")
            raise
        except Exception as e:
            logger.error(f"Error reading CSV file: {e}")
            raise
    
    def read_data_chunked(
        self,
        chunksize: int = 1000,
        skip_rows: Optional[int] = None
    ):
        """
        Read CSV file in chunks (generator).
        Useful for large files to avoid memory issues.
        
        Args:
            chunksize: Number of rows per chunk
            skip_rows: Number of rows to skip
        
        Yields:
            List of dictionaries for each chunk
        """
        try:
            logger.info(f"Reading CSV in chunks of {chunksize}: {self.file_path}")
            
            chunks = pd.read_csv(
                self.file_path,
                chunksize=chunksize,
                skiprows=skip_rows
            )
            
            for chunk in chunks:
                # Clean column names
                chunk.columns = [col.strip().lower() for col in chunk.columns]
                
                # Convert to list of dictionaries
                records = chunk.where(pd.notna(chunk), None).to_dict(orient="records")
                
                logger.info(f"Yielding chunk with {len(records)} records")
                yield records
        
        except Exception as e:
            logger.error(f"Error reading CSV chunks: {e}")
            raise
    
    def get_file_info(self) -> Dict[str, Any]:
        """Get information about CSV file."""
        try:
            df = pd.read_csv(self.file_path, nrows=0)  # Read only header
            
            file_stats = self.file_path.stat()
            
            return {
                "file_path": str(self.file_path),
                "file_size_bytes": file_stats.st_size,
                "file_size_mb": file_stats.st_size / (1024 * 1024),
                "columns": list(df.columns),
                "column_count": len(df.columns),
                "modification_time": file_stats.st_mtime
            }
        except Exception as e:
            logger.error(f"Error getting file info: {e}")
            raise


def calculate_record_hash(record: Dict[str, Any]) -> str:
    """Calculate SHA-256 hash of a record for deduplication."""
    record_json = json.dumps(record, sort_keys=True, default=str)
    return hashlib.sha256(record_json.encode()).hexdigest()
