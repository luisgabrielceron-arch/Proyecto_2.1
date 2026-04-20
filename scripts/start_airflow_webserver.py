"""
Start Airflow Webserver
Use this to access the Airflow UI at http://localhost:8080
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

def start_webserver():
    """Start Airflow webserver"""
    
    project_root = os.path.join(os.path.dirname(__file__), '..')
    airflow_home = os.path.join(project_root, 'airflow_home')
    
    # Set environment
    os.environ['AIRFLOW_HOME'] = airflow_home
    os.environ['AIRFLOW__CORE__LOAD_EXAMPLES'] = 'false'
    os.environ['AIRFLOW__CORE__LOAD_DEFAULT_CONNECTIONS'] = 'false'
    
    logger.info("\n" + "=" * 80)
    logger.info("STARTING AIRFLOW WEBSERVER")
    logger.info("=" * 80)
    logger.info(f"\nAirflow Home: {airflow_home}")
    logger.info("\n► Starting webserver (this may take 30-60 seconds)...")
    logger.info("   Access UI at: http://localhost:8080")
    logger.info("\nPress Ctrl+C to stop\n")
    
    try:
        subprocess.run(
            [sys.executable, '-m', 'airflow', 'webserver', '--port', '8080'],
            cwd=project_root,
            check=False
        )
    except KeyboardInterrupt:
        logger.info("\n✓ Webserver stopped")
    except Exception as e:
        logger.error(f"✗ Error starting webserver: {str(e)}")

if __name__ == '__main__':
    start_webserver()
