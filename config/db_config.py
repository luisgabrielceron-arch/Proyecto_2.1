"""
Database configuration for PostgreSQL
Supports environment variables for secure credential management
"""

import os
from sqlalchemy import create_engine, text
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Database credentials from environment variables or defaults
DB_HOST = os.getenv('DB_HOST', 'localhost')
DB_PORT = os.getenv('DB_PORT', '5432')
DB_USER = os.getenv('DB_USER', 'postgres')
DB_PASS = os.getenv('DB_PASS', 'postgres')
DB_NAME = os.getenv('DB_NAME', 'internet_colombia')

# PostgreSQL connection string
DATABASE_URL = f"postgresql://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{DB_NAME}"

def get_connection_string():
    """Get the database connection string (hideshow credentials)"""
    safe_url = DATABASE_URL.replace(DB_PASS, '***')
    return safe_url

def get_engine(echo=False):
    """
    Create and return SQLAlchemy engine
    
    Args:
        echo (bool): If True, print SQL statements
    
    Returns:
        sqlalchemy.engine.Engine: Database engine
    """
    try:
        engine = create_engine(
            DATABASE_URL,
            echo=echo,
            pool_size=10,
            max_overflow=20,
            pool_pre_ping=True,  # Verify connections before using
            connect_args={"connect_timeout": 5}
        )
        logger.info(f"✓ Database engine created: {DB_HOST}:{DB_PORT}/{DB_NAME}")
        return engine
    except Exception as e:
        logger.error(f"✗ Failed to create database engine: {str(e)}")
        raise

def test_connection():
    """
    Test database connection
    
    Returns:
        bool: True if connection successful, False otherwise
    """
    try:
        engine = get_engine()
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
            logger.info("✓ Database connection successful")
            return True
    except Exception as e:
        logger.error(f"✗ Database connection failed: {str(e)}")
        return False

if __name__ == "__main__":
    # Test connection when run directly
    print(f"Database: {get_connection_string()}")
    if test_connection():
        print("✓ Connection test passed")
    else:
        print("✗ Connection test failed")
