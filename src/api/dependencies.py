"""FastAPI dependencies."""
from src.database.db import DatabaseManager
from src.config import get_settings

# Initialize settings
settings = get_settings()

# Initialize database manager (singleton)
_db_manager = None


def get_db_manager() -> DatabaseManager:
    """Get or create database manager instance."""
    global _db_manager
    if _db_manager is None:
        _db_manager = DatabaseManager(settings.database_url)
    return _db_manager


def close_db_manager():
    """Close database manager."""
    global _db_manager
    if _db_manager:
        _db_manager.close()
        _db_manager = None
