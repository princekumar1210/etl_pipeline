"""Configuration management for ETL pipeline."""
from pydantic_settings import BaseSettings
from typing import Optional
import os


class Settings(BaseSettings):
    """Application settings from environment variables."""

    # Database Configuration
    db_host: str = "localhost"
    db_port: int = 5432
    db_name: str = "etl_db"
    db_user: str = "postgres"
    db_password: str
    
    # API Configuration
    api_key: str
    api_base_url: str
    api_timeout: int = 30
    
    # CSV Configuration
    csv_source_path: str = "data/source.csv"
    
    # Application Settings
    log_level: str = "INFO"
    batch_size: int = 1000
    max_retries: int = 3
    retry_delay: int = 5

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

    @property
    def database_url(self) -> str:
        """Generate database connection string."""
        return (
            f"postgresql://{self.db_user}:{self.db_password}@"
            f"{self.db_host}:{self.db_port}/{self.db_name}"
        )


def get_settings() -> Settings:
    """Load and return application settings."""
    try:
        return Settings()
    except Exception as e:
        raise RuntimeError(
            f"Failed to load configuration. Ensure .env file exists and "
            f"contains required variables. Error: {e}"
        )
