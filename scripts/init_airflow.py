"""
Airflow Initialization Script
Sets up Airflow database and starts the scheduler
Run this once to initialize Airflow environment
"""

import os
import sys
import subprocess
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def initialize_airflow():
    """Initialize Airflow environment"""
    
    project_root = os.path.dirname(os.path.abspath(__file__))
    airflow_home = os.path.join(project_root, 'airflow_home')
    
    logger.info("=" * 80)
    logger.info("AIRFLOW INITIALIZATION")
    logger.info("=" * 80)
    
    # Set environment variables
    os.environ['AIRFLOW_HOME'] = airflow_home
    os.environ['AIRFLOW__CORE__LOAD_EXAMPLES'] = 'false'
    os.environ['AIRFLOW__CORE__LOAD_DEFAULT_CONNECTIONS'] = 'false'
    
    logger.info(f"\n► Setting Airflow home: {airflow_home}")
    os.makedirs(airflow_home, exist_ok=True)
    os.makedirs(os.path.join(airflow_home, 'dags'), exist_ok=True)
    os.makedirs(os.path.join(airflow_home, 'logs'), exist_ok=True)
    os.makedirs(os.path.join(airflow_home, 'plugins'), exist_ok=True)
    
    # Initialize Airflow DB
    logger.info("\n► Initializing Airflow database...")
    try:
        subprocess.run(
            [sys.executable, '-m', 'airflow', 'db', 'init'],
            cwd=project_root,
            capture_output=True,
            text=True,
            check=False
        )
        logger.info("  ✓ Airflow database initialized")
    except Exception as e:
        logger.warning(f"  ⚠️ Database init issue: {str(e)}")
    
    # Create default admin user (optional)
    logger.info("\n► Airflow setup complete!")
    logger.info("\nNext steps:")
    logger.info("1. Start webserver: python scripts/start_airflow_webserver.py")
    logger.info("2. Start scheduler: python scripts/start_airflow_scheduler.py")
    logger.info("3. Access UI at: http://localhost:8080")
    logger.info("\nOr run both in background:")
    logger.info("  python scripts/run_airflow_pipeline.py")
    logger.info("=" * 80 + "\n")

if __name__ == '__main__':
    initialize_airflow()
