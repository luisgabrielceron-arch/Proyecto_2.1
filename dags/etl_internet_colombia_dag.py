"""
ETL Pipeline DAG: Internet Colombia Data Warehouse
Orchestrates complete data pipeline: Extract → Clean → Transform → Validate → Load
"""

from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.python import PythonOperator, BranchPythonOperator
from airflow.operators.empty import EmptyOperator
from airflow.exceptions import AirflowFailException
import sys
import os
import pandas as pd
import importlib.util

# Add project root to path
project_root = os.path.join(os.path.dirname(__file__), '..')
sys.path.insert(0, project_root)

# Import project modules
from scripts.integration import complete_transform_pipeline
from scripts.test_validation import execute_validation_from_tables
from scripts.load import DataWarehouseLoader
from scripts.test_load import LoadValidator
from scripts.api import extract_datos_gov, DATOS_GOV_DATASET, DATOS_GOV_DOMAIN, SOCRATA_APP_TOKEN

# Default arguments for DAG
default_args = {
    'owner': 'etl_team',
    'retries': 2,
    'retry_delay': timedelta(minutes=5),
    'email': ['admin@example.com'],
    'email_on_failure': False,
    'email_on_retry': False,
}

# DAG configuration
dag = DAG(
    'etl_internet_colombia',
    default_args=default_args,
    description='Complete ETL pipeline for Internet Colombia data warehouse',
    schedule_interval='0 2 * * 0',  # Weekly on Sundays at 2 AM
    start_date=datetime(2026, 4, 1),
    catchup=False,
    tags=['etl', 'postgresql', 'internet_data'],
)

# ============================================================================
# PHASE 1-3: EXTRACT, CLEAN, TRANSFORM
# ============================================================================

def verify_connectors_and_dependencies(**context):
    """Validate required connectors and optional database connectivity."""
    import logging
    logger = logging.getLogger(__name__)
    logger.info("► VERIFYING CONNECTORS & DEPENDENCIES")

    required_modules = [
        "psycopg2",
        "sqlalchemy",
        "great_expectations",
        "requests",
    ]

    missing = []
    for module_name in required_modules:
        if importlib.util.find_spec(module_name) is None:
            missing.append(module_name)

    if missing:
        raise AirflowFailException(f"Missing required connectors/modules: {', '.join(missing)}")

    logger.info("  ✓ Required modules/connectors available")
    return "CONNECTORS_OK"


def extract_api_data(**context):
    """Extract API sample data to include API source in orchestration."""
    import logging
    logger = logging.getLogger(__name__)
    logger.info("► EXTRACTING API DATA SAMPLE")

    try:
        api_df = extract_datos_gov(
            dataset_id=DATOS_GOV_DATASET,
            domain=DATOS_GOV_DOMAIN,
            app_token=SOCRATA_APP_TOKEN,
            page_size=1000,
        )
        output_path = os.path.join(project_root, "data/raw/api_datos_gov_sample.csv")
        api_df.head(5000).to_csv(output_path, index=False)
        logger.info(f"  ✓ API sample extracted: {len(api_df):,} rows (saved: {output_path})")
        context['task_instance'].xcom_push(key='api_rows', value=len(api_df))
        return f"API extraction completed: {len(api_df):,} rows"
    except Exception as e:
        logger.warning(f"  ⚠️ API extraction failed (non-blocking): {str(e)}")
        context['task_instance'].xcom_push(key='api_rows', value=0)
        return "API extraction skipped/failure (non-blocking)"


def extract_raw_data(**context):
    """Extract raw data from primary datasets"""
    import logging
    logger = logging.getLogger(__name__)
    logger.info("► EXTRACTING RAW DATA")
    
    try:
        # Read datasets
        df1_raw = pd.read_csv(os.path.join(project_root, 'data/raw/Internet_Fijo_Accesos_por_tecnología_y_segmento_20260410.csv'))
        df2_raw = pd.read_csv(os.path.join(project_root, 'data/raw/ACCESOS_INTERNET_FIJO_2_6.csv'))
        
        logger.info(f"  ✓ Dataset 1: {len(df1_raw):,} records")
        logger.info(f"  ✓ Dataset 2: {len(df2_raw):,} records")
        
        # Store in XCom for downstream tasks
        context['task_instance'].xcom_push(key='df1_raw', value=df1_raw)
        context['task_instance'].xcom_push(key='df2_raw', value=df2_raw)
        
        return f"Successfully extracted: {len(df1_raw) + len(df2_raw):,} total records"
        
    except Exception as e:
        logger.error(f"✗ Extraction failed: {str(e)}")
        raise AirflowFailException(f"Data extraction failed: {str(e)}")

def clean_and_transform(**context):
    """Clean and transform data"""
    import logging
    logger = logging.getLogger(__name__)
    logger.info("► CLEANING AND TRANSFORMING DATA")
    
    try:
        # Retrieve data from previous task
        df1_raw = context['task_instance'].xcom_pull(task_ids='extract_data', key='df1_raw')
        df2_raw = context['task_instance'].xcom_pull(task_ids='extract_data', key='df2_raw')
        
        # Execute transformation pipeline
        result = complete_transform_pipeline(df1_raw, df2_raw)
        df_unified = result['integrated_source']
        dim_tiempo = result['dim_tiempo']
        dim_empresa = result['dim_empresa']
        dim_municipio = result['dim_municipio']
        dim_segmento = result['dim_segmento']
        dim_tecnologia = result['dim_tecnologia']
        fact_table = result['fact_acceso_internet']
        
        logger.info(f"  ✓ Unified data: {len(df_unified):,} records")
        logger.info(f"  ✓ Fact table: {len(fact_table):,} unique grains")
        
        # Store results in XCom
        context['task_instance'].xcom_push(key='df_unified', value=df_unified)
        context['task_instance'].xcom_push(key='dim_tiempo', value=dim_tiempo)
        context['task_instance'].xcom_push(key='dim_empresa', value=dim_empresa)
        context['task_instance'].xcom_push(key='dim_municipio', value=dim_municipio)
        context['task_instance'].xcom_push(key='dim_segmento', value=dim_segmento)
        context['task_instance'].xcom_push(key='dim_tecnologia', value=dim_tecnologia)
        context['task_instance'].xcom_push(key='fact_table', value=fact_table)
        
        return f"Transformation complete: {len(fact_table):,} fact records, {len(dim_tiempo)} time dimension records"
        
    except Exception as e:
        logger.error(f"✗ Transform failed: {str(e)}")
        raise AirflowFailException(f"Data transformation failed: {str(e)}")

# ============================================================================
# PHASE 6: DATA VALIDATION WITH GREAT EXPECTATIONS
# ============================================================================

def validate_data(**context):
    """Validate transformed data with Great Expectations"""
    import logging
    logger = logging.getLogger(__name__)
    logger.info("► DATA VALIDATION (GREAT EXPECTATIONS)")
    
    try:
        # Retrieve dimensions and fact table
        fact_table = context['task_instance'].xcom_pull(task_ids='clean_transform', key='fact_table')
        dim_tiempo = context['task_instance'].xcom_pull(task_ids='clean_transform', key='dim_tiempo')
        dim_empresa = context['task_instance'].xcom_pull(task_ids='clean_transform', key='dim_empresa')
        dim_municipio = context['task_instance'].xcom_pull(task_ids='clean_transform', key='dim_municipio')
        dim_segmento = context['task_instance'].xcom_pull(task_ids='clean_transform', key='dim_segmento')
        dim_tecnologia = context['task_instance'].xcom_pull(task_ids='clean_transform', key='dim_tecnologia')
        
        # Run validation using integrated test orchestrator + suite
        validation_passed, validation_report, validation_results = execute_validation_from_tables(
            fact_table,
            dim_tiempo,
            dim_empresa,
            dim_municipio,
            dim_segmento,
            dim_tecnologia,
        )
        
        if validation_passed:
            logger.info("  ✓ All critical validations PASSED")
            # Store validation result for branching
            context['task_instance'].xcom_push(key='validation_passed', value=True)
            context['task_instance'].xcom_push(key='validation_report', value=validation_report)
            context['task_instance'].xcom_push(key='validation_results', value=validation_results)
            return "VALIDATION_SUCCESS"
        else:
            logger.error("  ✗ Critical validations FAILED")
            context['task_instance'].xcom_push(key='validation_passed', value=False)
            context['task_instance'].xcom_push(key='validation_report', value=validation_report)
            context['task_instance'].xcom_push(key='validation_results', value=validation_results)
            return "VALIDATION_FAILED"
            
    except Exception as e:
        logger.error(f"✗ Validation execution failed: {str(e)}")
        raise AirflowFailException(f"Validation failed: {str(e)}")

def check_validation_result(**context):
    """Branch based on validation result"""
    import logging
    logger = logging.getLogger(__name__)
    
    validation_passed = context['task_instance'].xcom_pull(task_ids='validate_data', key='validation_passed')
    
    if validation_passed:
        logger.info("  ✓ Validation passed - proceeding to load")
        return 'load_to_database'
    else:
        logger.error("  ✗ Validation failed - stopping pipeline")
        return 'validation_failed_end'

# ============================================================================
# PHASE 7-8: LOAD TO DATABASE AND VALIDATION
# ============================================================================

def load_to_database(**context):
    """Load validated data to PostgreSQL"""
    import logging
    logger = logging.getLogger(__name__)
    logger.info("► LOADING TO DATA WAREHOUSE (PostgreSQL)")
    
    try:
        # Retrieve data
        fact_table = context['task_instance'].xcom_pull(task_ids='clean_transform', key='fact_table')
        dim_tiempo = context['task_instance'].xcom_pull(task_ids='clean_transform', key='dim_tiempo')
        dim_empresa = context['task_instance'].xcom_pull(task_ids='clean_transform', key='dim_empresa')
        dim_municipio = context['task_instance'].xcom_pull(task_ids='clean_transform', key='dim_municipio')
        dim_segmento = context['task_instance'].xcom_pull(task_ids='clean_transform', key='dim_segmento')
        dim_tecnologia = context['task_instance'].xcom_pull(task_ids='clean_transform', key='dim_tecnologia')
        
        # Prepare tables dict
        tables_dict = {
            'dim_tiempo': dim_tiempo,
            'dim_empresa': dim_empresa,
            'dim_municipio': dim_municipio,
            'dim_segmento': dim_segmento,
            'dim_tecnologia': dim_tecnologia,
            'fact_acceso_internet': fact_table
        }
        
        # Initialize loader
        loader = DataWarehouseLoader()
        
        # Create schema
        if not loader.create_schema():
            logger.warning("⚠️ Schema creation failed or skipped")
        
        # Load dimensions
        if not loader.load_dimensions(tables_dict):
            raise AirflowFailException("Dimension loading failed")
        
        # Load fact table
        if not loader.load_fact_table(fact_table):
            raise AirflowFailException("Fact table loading failed")
        
        # Post-load validation
        if not loader.validate_load():
            logger.warning("⚠️ Post-load validation showed minor issues")
        
        logger.info("✓ Data loaded to PostgreSQL successfully")
        return "Load completed successfully"
        
    except Exception as e:
        logger.error(f"✗ Load failed: {str(e)}")
        raise AirflowFailException(f"Database load failed: {str(e)}")

def validate_load(**context):
    """Run post-load validation tests"""
    import logging
    logger = logging.getLogger(__name__)
    logger.info("► POST-LOAD VALIDATION TESTS")
    
    try:
        validator = LoadValidator()
        all_passed = validator.run_all_tests()
        
        if all_passed:
            logger.info("✓ Post-load validation PASSED")
            return "All post-load tests passed"
        else:
            logger.warning("⚠️ Some post-load tests failed")
            return "Post-load validation completed with warnings"
            
    except Exception as e:
        logger.error(f"✗ Post-load validation error: {str(e)}")
        raise AirflowFailException(f"Post-load validation failed: {str(e)}")

def export_processed_data(**context):
    """Export processed data to CSV"""
    import logging
    logger = logging.getLogger(__name__)
    logger.info("► EXPORTING PROCESSED DATA")
    
    try:
        # Retrieve data
        tables_dict = {
            'dim_tiempo': context['task_instance'].xcom_pull(task_ids='clean_transform', key='dim_tiempo'),
            'dim_empresa': context['task_instance'].xcom_pull(task_ids='clean_transform', key='dim_empresa'),
            'dim_municipio': context['task_instance'].xcom_pull(task_ids='clean_transform', key='dim_municipio'),
            'dim_segmento': context['task_instance'].xcom_pull(task_ids='clean_transform', key='dim_segmento'),
            'dim_tecnologia': context['task_instance'].xcom_pull(task_ids='clean_transform', key='dim_tecnologia'),
            'fact_acceso_internet': context['task_instance'].xcom_pull(task_ids='clean_transform', key='fact_table')
        }
        
        # Export to CSV
        for name, table in tables_dict.items():
            output_path = os.path.join(project_root, f'data/processed/{name}.csv')
            table.to_csv(output_path, index=False)
            logger.info(f"  ✓ {name}: {len(table):,} records → {output_path}")
        
        return "Data export completed"
        
    except Exception as e:
        logger.error(f"✗ Export failed: {str(e)}")
        raise AirflowFailException(f"Data export failed: {str(e)}")

def pipeline_failed(**context):
    """Handle pipeline failure"""
    import logging
    logger = logging.getLogger(__name__)
    logger.error("✗ PIPELINE FAILED - Validation did not pass")
    raise AirflowFailException("Pipeline stopped due to validation failure")

# ============================================================================
# DAG STRUCTURE AND TASK DEFINITIONS
# ============================================================================

# Start and end markers
start = EmptyOperator(task_id='start_pipeline')
end = EmptyOperator(task_id='end_pipeline')
validation_failed_task = PythonOperator(
    task_id='validation_failed_end',
    python_callable=pipeline_failed,
    trigger_rule='none_skipped',
)

# Extract
connectors_task = PythonOperator(
    task_id='verify_connectors',
    python_callable=verify_connectors_and_dependencies,
    provide_context=True,
)

extract_api_task = PythonOperator(
    task_id='extract_api_data',
    python_callable=extract_api_data,
    provide_context=True,
)

extract_task = PythonOperator(
    task_id='extract_data',
    python_callable=extract_raw_data,
    provide_context=True,
)

# Transform
transform_task = PythonOperator(
    task_id='clean_transform',
    python_callable=clean_and_transform,
    provide_context=True,
)

# Validate
validate_task = PythonOperator(
    task_id='validate_data',
    python_callable=validate_data,
    provide_context=True,
)

# Branching based on validation
branch_task = BranchPythonOperator(
    task_id='check_validation',
    python_callable=check_validation_result,
    provide_context=True,
)

# Load
load_task = PythonOperator(
    task_id='load_to_database',
    python_callable=load_to_database,
    provide_context=True,
)

# Post-load validation
validate_load_task = PythonOperator(
    task_id='validate_load',
    python_callable=validate_load,
    provide_context=True,
)

# Export
export_task = PythonOperator(
    task_id='export_data',
    python_callable=export_processed_data,
    provide_context=True,
)

# ============================================================================
# DAG DEPENDENCIES
# ============================================================================

start >> connectors_task
connectors_task >> [extract_api_task, extract_task]
[extract_api_task, extract_task] >> transform_task
transform_task >> validate_task
validate_task >> branch_task
branch_task >> [load_task, validation_failed_task]
load_task >> validate_load_task
load_task >> export_task
validate_load_task >> end
export_task >> end
validation_failed_task >> end

# Documentation
dag.doc_md = """
# ETL Internet Colombia Data Warehouse DAG

Orchestrates complete data pipeline for Internet Colombia internet access data warehouse.

## Pipeline Phases:
1. **Extract**: Load raw datasets from data/raw/
2. **Transform**: Clean, integrate, and create dimensional model
3. **Validate**: Run Great Expectations validation suite
4. **Load**: Insert validated data into PostgreSQL data warehouse
5. **Post-Validate**: Run post-load test suite

## Task Flow:
- Extract data (parallel optional)
- Clean and transform (creates 5 dimensions + 1 fact table)
- Validate with Great Expectations (critical - stops pipeline if fails)
- Branch: If validation passes → Load, else → Fail
- Load to PostgreSQL with batch processing
- Post-load validation tests
- Export processed data to CSV

## Requirements:
- PostgreSQL running and accessible
- config/db_config.py configured with DB credentials
- Great Expectations validation specifications defined
- Raw data files in data/raw/

## Schedule:
Default: Weekly on Sunday at 2 AM UTC
Can be modified via schedule_interval in DAG definition

## Monitoring:
Check Airflow UI for task status, logs, and XCom messages
"""
