"""API routes and endpoints."""
from . import data, health, stats
from .dependencies import get_db_manager, close_db_manager

__all__ = [
    "data",
    "health",
    "stats",
    "get_db_manager",
    "close_db_manager",
]
