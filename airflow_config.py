"""
Airflow Configuration
Sets up Airflow home, environment, and DAG settings
"""

import os

# Set Airflow home
AIRFLOW_HOME = os.path.join(os.path.dirname(__file__), 'airflow_home')

# Create airflow_home directory if it doesn't exist
os.makedirs(AIRFLOW_HOME, exist_ok=True)
os.environ['AIRFLOW_HOME'] = AIRFLOW_HOME

# Basic Airflow Settings
AIRFLOW__CORE__DAGS_FOLDER = os.path.join(os.path.dirname(__file__), 'dags')
AIRFLOW__CORE__BASE_LOG_FOLDER = os.path.join(AIRFLOW_HOME, 'logs')
AIRFLOW__CORE__PLUGINS_FOLDER = os.path.join(AIRFLOW_HOME, 'plugins')

# DAG Settings
AIRFLOW__CORE__LOAD_EXAMPLES = False
AIRFLOW__CORE__LOAD_DEFAULT_CONNECTIONS = False
AIRFLOW__WEBSERVER__EXPOSE_CONFIG = False

print(f"✓ Airflow Home: {AIRFLOW_HOME}")
print(f"✓ DAGs Folder: {AIRFLOW__CORE__DAGS_FOLDER}")
print(f"✓ Logs Folder: {AIRFLOW__CORE__BASE_LOG_FOLDER}")
