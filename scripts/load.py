"""
Load Phase: Load validated data into PostgreSQL Data Warehouse
Handles dimension tables first, then fact table with referential integrity
"""

import pandas as pd
import logging
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from config.db_config import get_engine, test_connection

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class DataWarehouseLoader:
    """Load validated data into PostgreSQL data warehouse"""
    
    def __init__(self):
        """Initialize loader with database engine"""
        self.engine = get_engine()
        self.batch_size = 50000  # Insert in batches for large tables
        
    def create_schema(self):
        """Create the star schema if it doesn't exist"""
        logger.info("Creating database schema...")
        schema_path = 'sql/schema.sql'
        
        if not os.path.exists(schema_path):
            logger.error(f"Schema file not found: {schema_path}")
            return False
            
        try:
            with open(schema_path, 'r') as f:
                schema_sql = f.read()
            
            with self.engine.connect() as conn:
                # Execute each SQL statement separately
                for statement in schema_sql.split(';'):
                    stmt = statement.strip()
                    if stmt:
                        conn.execute(text(stmt))
                conn.commit()
                logger.info("✓ Database schema created successfully")
                return True
                
        except Exception as e:
            logger.error(f"✗ Failed to create schema: {str(e)}")
            return False
    
    def load_dimensions(self, dimensions_dict):
        """Load dimension tables into data warehouse"""
        logger.info("\n" + "="*70)
        logger.info("LOADING DIMENSION TABLES")
        logger.info("="*70)
        
        try:
            # Dimension load order (no dependencies)
            dim_order = [
                'dim_tiempo',
                'dim_empresa',
                'dim_municipio',
                'dim_segmento',
                'dim_tecnologia'
            ]
            
            for dim_name in dim_order:
                if dim_name not in dimensions_dict:
                    logger.warning(f"  ⚠️ {dim_name} not found in input data")
                    continue
                
                dim_data = dimensions_dict[dim_name].copy()
                
                try:
                    # Rename columns to lowercase for database
                    dim_data.columns = dim_data.columns.str.lower()
                    
                    # Remove id column if present (auto-generated)
                    if 'id_' + dim_name.split('_')[1] in dim_data.columns:
                        dim_data = dim_data.drop(columns=['id_' + dim_name.split('_')[1]])
                    
                    # Insert data
                    dim_data.to_sql(
                        dim_name,
                        self.engine,
                        if_exists='append',
                        index=False,
                        method='multi',
                        chunksize=self.batch_size
                    )
                    
                    # Count records
                    with self.engine.connect() as conn:
                        result = conn.execute(text(f"SELECT COUNT(*) FROM {dim_name}"))
                        count = result.scalar()
                        logger.info(f"  ✓ {dim_name}: {count:,} records loaded")
                        
                except IntegrityError as e:
                    if 'duplicate' in str(e).lower() or 'unique' in str(e).lower():
                        logger.warning(f"  ⚠️ {dim_name}: Some records already exist (skipping duplicates)")
                    else:
                        raise
                        
            logger.info("\n✓ Dimension loading complete")
            return True
            
        except Exception as e:
            logger.error(f"✗ Dimension loading failed: {str(e)}")
            raise
    
    def load_fact_table(self, fact_table, show_progress=True):
        """Load fact table into data warehouse with validation"""
        logger.info("\n" + "="*70)
        logger.info("LOADING FACT TABLE")
        logger.info("="*70)
        
        try:
            # Copy and prepare data
            fact_data = fact_table.copy()
            fact_data.columns = fact_data.columns.str.lower()
            
            # Remove id_fact if present (auto-generated)
            if 'id_fact' in fact_data.columns:
                fact_data = fact_data.drop(columns=['id_fact'])
            
            logger.info(f"  Preparing {len(fact_data):,} records for load...")
            
            # Validate foreign keys exist in dimensions
            logger.info("  Validating foreign key references...")
            
            fk_validations = {
                'id_tiempo': 'dim_tiempo',
                'id_empresa': 'dim_empresa',
                'id_municipio': 'dim_municipio',
                'id_segmento': 'dim_segmento',
                'id_tecnologia': 'dim_tecnologia'
            }
            
            with self.engine.connect() as conn:
                for fk_col, dim_table in fk_validations.items():
                    # Get unique values from fact table
                    unique_fk_values = fact_data[fk_col].unique()
                    
                    # Build SQL query to check if all FK values exist
                    id_col = f"id_{dim_table.split('_')[1]}"
                    placeholders = ','.join(['%s'] * len(unique_fk_values))
                    
                    result = conn.execute(text(f"""
                        SELECT COUNT(*) FROM {dim_table} WHERE {id_col} IN ({placeholders})
                    """), {f"param_{i}": val for i, val in enumerate(unique_fk_values)})
                    
                    found_count = result.scalar()
                    missing_count = len(unique_fk_values) - found_count
                    
                    if missing_count > 0:
                        logger.warning(f"    ⚠️ {fk_col} → {dim_table}: {missing_count} missing values")
                    else:
                        logger.info(f"    ✓ {fk_col} → {dim_table}: All {found_count} values present")
            
            # Insert fact table in batches
            logger.info(f"  Inserting {len(fact_data):,} records...")
            
            fact_data.to_sql(
                'fact_acceso_internet',
                self.engine,
                if_exists='append',
                index=False,
                method='multi',
                chunksize=self.batch_size
            )
            
            # Verify insertion
            with self.engine.connect() as conn:
                result = conn.execute(text("SELECT COUNT(*) FROM fact_acceso_internet"))
                count = result.scalar()
                logger.info(f"  ✓ Fact table: {count:,} total records in database")
            
            logger.info("\n✓ Fact table loading complete")
            return True
            
        except IntegrityError as e:
            logger.error(f"✗ Referential integrity violation: {str(e)}")
            logger.error("  Causes: Non-existent FK values or duplicate unique constraints")
            raise
        except Exception as e:
            logger.error(f"✗ Fact table loading failed: {str(e)}")
            raise
    
    def validate_load(self):
        """Validate data warehouse after load"""
        logger.info("\n" + "="*70)
        logger.info("POST-LOAD VALIDATION")
        logger.info("="*70)
        
        try:
            with self.engine.connect() as conn:
                # Table row counts
                tables = {
                    'dim_tiempo': 40,
                    'dim_empresa': 2013,
                    'dim_municipio': 1223,
                    'dim_segmento': 10,
                    'dim_tecnologia': 17,
                    'fact_acceso_internet': 812163
                }
                
                logger.info("  Row Count Validation:")
                for table_name, expected in tables.items():
                    result = conn.execute(text(f"SELECT COUNT(*) FROM {table_name}"))
                    actual = result.scalar()
                    variance = abs(actual - expected) / expected * 100 if expected > 0 else 0
                    
                    if actual == expected:
                        status = "✓"
                    elif actual > 0:
                        status = "⚠️"
                    else:
                        status = "✗"
                    
                    logger.info(f"    {status} {table_name}: {actual:,} (expected {expected:,}, {variance:.1f}% variance)")
                
                # Referential integrity checks
                logger.info("\n  Referential Integrity:")
                fk_checks = [
                    ('id_tiempo', 'dim_tiempo', 'id_tiempo'),
                    ('id_empresa', 'dim_empresa', 'id_empresa'),
                    ('id_municipio', 'dim_municipio', 'id_municipio'),
                    ('id_segmento', 'dim_segmento', 'id_segmento'),
                    ('id_tecnologia', 'dim_tecnologia', 'id_tecnologia'),
                ]
                
                for fk_col, ref_table, ref_pk in fk_checks:
                    result = conn.execute(text(f"""
                        SELECT COUNT(*) FROM fact_acceso_internet f
                        WHERE NOT EXISTS (
                            SELECT 1 FROM {ref_table} d WHERE f.{fk_col} = d.{ref_pk}
                        )
                    """))
                    
                    orphaned = result.scalar() or 0
                    status = "✓" if orphaned == 0 else "✗"
                    logger.info(f"    {status} {fk_col}: {orphaned} orphaned records")
                
                logger.info("\n✓ Post-load validation complete")
                return True
                
        except Exception as e:
            logger.error(f"✗ Validation failed: {str(e)}")
            return False

def load_data(tables_dict):
    """Legacy interface for compatibility"""
    
    loader = DataWarehouseLoader()
    
    # Create schema
    if not loader.create_schema():
        return False
    
    # Load dimensions
    try:
        if not loader.load_dimensions(tables_dict):
            return False
    except Exception as e:
        logger.error(f"Failed to load dimensions: {str(e)}")
        return False
    
    # Load fact table
    try:
        if not loader.load_fact_table(tables_dict.get('fact_acceso_internet')):
            return False
    except Exception as e:
        logger.error(f"Failed to load fact table: {str(e)}")
        return False
    
    # Validate
    return loader.validate_load()

def main():
    """Main load pipeline"""
    
    logger.info("\n" + "="*80)
    logger.info("ETL PIPELINE - PHASE 8: LOAD TO DATA WAREHOUSE")
    logger.info("="*80)
    
    try:
        # Test connection
        logger.info("\n► Testing database connection...")
        try:
            test_connection()
            logger.info("✓ Database connection successful")
        except Exception as e:
            logger.error(f"✗ Database connection failed: {str(e)}")
            logger.error("  Check PostgreSQL is running and config/db_config.py is correct")
            return False
        
        # Initialize loader
        loader = DataWarehouseLoader()
        
        # Create schema
        logger.info("\n► Creating database schema...")
        if not loader.create_schema():
            return False
        
        # For standalone testing, you would load data here
        # In production, this would be called from main.py with actual data
        
        logger.info("\n" + "="*80)
        logger.info("Load module ready. Call load_data() from main.py to load data.")
        logger.info("="*80)
        return True
        
    except Exception as e:
        logger.error(f"\n✗ Load pipeline failed: {str(e)}")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
