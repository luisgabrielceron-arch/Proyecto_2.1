"""
Start Airflow Scheduler
Use this to trigger DAG runs on schedule
Run this in a separate terminal from webserver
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

def start_scheduler():
    """Start Airflow scheduler"""
    
    project_root = os.path.join(os.path.dirname(__file__), '..')
    airflow_home = os.path.join(project_root, 'airflow_home')
    
    # Set environment
    os.environ['AIRFLOW_HOME'] = airflow_home
    os.environ['AIRFLOW__CORE__LOAD_EXAMPLES'] = 'false'
    os.environ['AIRFLOW__CORE__LOAD_DEFAULT_CONNECTIONS'] = 'false'
    
    logger.info("\n" + "=" * 80)
    logger.info("STARTING AIRFLOW SCHEDULER")
    logger.info("=" * 80)
    logger.info(f"\nAirflow Home: {airflow_home}")
    logger.info("\n► Starting scheduler...")
    logger.info("   Scheduler will monitor DAGs and trigger runs")
    logger.info("   Check webserver (http://localhost:8080) for DAG status")
    logger.info("\nPress Ctrl+C to stop\n")
    
    try:
        subprocess.run(
            [sys.executable, '-m', 'airflow', 'scheduler'],
            cwd=project_root,
            check=False
        )
    except KeyboardInterrupt:
        logger.info("\n✓ Scheduler stopped")
    except Exception as e:
        logger.error(f"✗ Error starting scheduler: {str(e)}")

if __name__ == '__main__':
    start_scheduler()
