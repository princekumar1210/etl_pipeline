#!/usr/bin/env python3
"""Main entry point for ETL pipeline."""
import sys
import logging
from src.pipeline import ETLPipeline
from src.config import get_settings
from src.logger import setup_logging


def main():
    """Run the ETL pipeline."""
    try:
        # Load settings
        settings = get_settings()
        
        # Setup logging
        setup_logging(settings.log_level)
        logger = logging.getLogger(__name__)
        
        logger.info("=" * 50)
        logger.info("Starting ETL Pipeline")
        logger.info("=" * 50)
        
        # Initialize and run pipeline
        pipeline = ETLPipeline(settings)
        pipeline.setup()
        pipeline.run(incremental=True)
        
        logger.info("=" * 50)
        logger.info("ETL Pipeline completed successfully")
        logger.info("=" * 50)
        
        pipeline.close()
        return 0
    
    except Exception as e:
        logger.error(f"ETL Pipeline failed: {e}", exc_info=True)
        return 1


if __name__ == "__main__":
    sys.exit(main())
