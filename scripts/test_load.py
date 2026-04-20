"""
Load Validation Phase: Test data warehouse after load
Validates row counts, referential integrity, data quality, and query performance
"""

import pandas as pd
import logging
from sqlalchemy import text
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from config.db_config import get_engine

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class LoadValidator:
    """Validate data warehouse after load"""
    
    def __init__(self):
        """Initialize validator with database engine"""
        self.engine = get_engine()
        self.results = {
            'passed': 0,
            'failed': 0,
            'warnings': 0,
            'tests': []
        }
    
    def log_test(self, name, status, message, details=None):
        """Log a test result"""
        icon = "✓" if status == "PASS" else "✗" if status == "FAIL" else "⚠️"
        logger.info(f"  {icon} {name}: {message}")
        
        if status == "PASS":
            self.results['passed'] += 1
        elif status == "FAIL":
            self.results['failed'] += 1
        else:
            self.results['warnings'] += 1
        
        self.results['tests'].append({
            'name': name,
            'status': status,
            'message': message,
            'details': details
        })
    
    def test_table_exists(self):
        """Test that all required tables exist"""
        logger.info("\n" + "="*70)
        logger.info("TABLE EXISTENCE TESTS")
        logger.info("="*70)
        
        required_tables = [
            'dim_tiempo', 'dim_empresa', 'dim_municipio', 'dim_segmento',
            'dim_tecnologia', 'fact_acceso_internet'
        ]
        
        try:
            with self.engine.connect() as conn:
                for table in required_tables:
                    result = conn.execute(text(f"""
                        SELECT EXISTS (
                            SELECT 1 FROM information_schema.tables 
                            WHERE table_schema = 'public' AND table_name = '{table}'
                        )
                    """))
                    
                    exists = result.scalar()
                    if exists:
                        self.log_test(
                            f"Table {table}",
                            "PASS",
                            f"Table '{table}' exists in database"
                        )
                    else:
                        self.log_test(
                            f"Table {table}",
                            "FAIL",
                            f"Table '{table}' not found in database"
                        )
        except Exception as e:
            logger.error(f"Error checking tables: {str(e)}")
            self.log_test("Table Existence", "FAIL", str(e))
    
    def test_row_counts(self):
        """Test that dimensions and fact table have expected row counts"""
        logger.info("\n" + "="*70)
        logger.info("ROW COUNT TESTS")
        logger.info("="*70)
        
        expected_counts = {
            'dim_tiempo': (40, 40),              # Exact: 10 years * 4 quarters
            'dim_empresa': (2000, 2100),         # ~2013 companies
            'dim_municipio': (1200, 1300),       # ~1223 municipalities
            'dim_segmento': (10, 10),            # Exact: 10 segments
            'dim_tecnologia': (15, 20),          # ~17 technologies
            'fact_acceso_internet': (800000, 850000)  # ~812,163 grains
        }
        
        try:
            with self.engine.connect() as conn:
                for table, (min_count, max_count) in expected_counts.items():
                    result = conn.execute(text(f"SELECT COUNT(*) FROM {table}"))
                    actual_count = result.scalar()
                    
                    if min_count <= actual_count <= max_count:
                        self.log_test(
                            f"Row Count {table}",
                            "PASS",
                            f"{actual_count:,} records (expected {min_count:,}-{max_count:,})"
                        )
                    else:
                        self.log_test(
                            f"Row Count {table}",
                            "FAIL",
                            f"{actual_count:,} records (expected {min_count:,}-{max_count:,})"
                        )
        except Exception as e:
            logger.error(f"Error counting rows: {str(e)}")
            self.log_test("Row Counts", "FAIL", str(e))
    
    def test_primary_keys(self):
        """Test that primary keys are unique (no duplicates)"""
        logger.info("\n" + "="*70)
        logger.info("PRIMARY KEY TESTS")
        logger.info("="*70)
        
        pk_queries = {
            'dim_tiempo': "SELECT COUNT(DISTINCT id_tiempo) FROM dim_tiempo",
            'dim_empresa': "SELECT COUNT(DISTINCT id_empresa) FROM dim_empresa",
            'dim_municipio': "SELECT COUNT(DISTINCT id_municipio) FROM dim_municipio",
            'dim_segmento': "SELECT COUNT(DISTINCT id_segmento) FROM dim_segmento",
            'dim_tecnologia': "SELECT COUNT(DISTINCT id_tecnologia) FROM dim_tecnologia",
            'fact_acceso_internet': """
                SELECT COUNT(DISTINCT (id_tiempo, id_empresa, id_municipio, id_segmento, id_tecnologia))
                FROM fact_acceso_internet
            """
        }
        
        try:
            with self.engine.connect() as conn:
                for table, query in pk_queries.items():
                    distinct_result = conn.execute(text(query))
                    distinct_count = distinct_result.scalar()
                    
                    total_result = conn.execute(text(f"SELECT COUNT(*) FROM {table}"))
                    total_count = total_result.scalar()
                    
                    duplicates = total_count - distinct_count
                    
                    if duplicates == 0:
                        self.log_test(
                            f"PK Uniqueness {table}",
                            "PASS",
                            f"{distinct_count:,} unique records (0 duplicates)"
                        )
                    else:
                        self.log_test(
                            f"PK Uniqueness {table}",
                            "FAIL",
                            f"{duplicates:,} duplicate records found"
                        )
        except Exception as e:
            logger.error(f"Error checking PKs: {str(e)}")
            self.log_test("Primary Keys", "FAIL", str(e))
    
    def test_foreign_keys(self):
        """Test referential integrity (all FKs exist in referenced tables)"""
        logger.info("\n" + "="*70)
        logger.info("REFERENTIAL INTEGRITY TESTS")
        logger.info("="*70)
        
        fk_checks = [
            ('fact_acceso_internet', 'id_tiempo', 'dim_tiempo', 'id_tiempo'),
            ('fact_acceso_internet', 'id_empresa', 'dim_empresa', 'id_empresa'),
            ('fact_acceso_internet', 'id_municipio', 'dim_municipio', 'id_municipio'),
            ('fact_acceso_internet', 'id_segmento', 'dim_segmento', 'id_segmento'),
            ('fact_acceso_internet', 'id_tecnologia', 'dim_tecnologia', 'id_tecnologia'),
        ]
        
        try:
            with self.engine.connect() as conn:
                for fk_table, fk_col, ref_table, ref_pk in fk_checks:
                    # Count orphaned records
                    orphaned_query = f"""
                        SELECT COUNT(*) FROM {fk_table} f
                        WHERE NOT EXISTS (
                            SELECT 1 FROM {ref_table} d WHERE f.{fk_col} = d.{ref_pk}
                        )
                    """
                    
                    result = conn.execute(text(orphaned_query))
                    orphaned_count = result.scalar() or 0
                    
                    if orphaned_count == 0:
                        self.log_test(
                            f"FK {fk_col} → {ref_table}",
                            "PASS",
                            "All foreign key references valid"
                        )
                    else:
                        self.log_test(
                            f"FK {fk_col} → {ref_table}",
                            "FAIL",
                            f"{orphaned_count} orphaned records"
                        )
        except Exception as e:
            logger.error(f"Error checking FKs: {str(e)}")
            self.log_test("Foreign Keys", "FAIL", str(e))
    
    def test_null_values(self):
        """Test that required columns don't have NULLs"""
        logger.info("\n" + "="*70)
        logger.info("NULL VALUE TESTS")
        logger.info("="*70)
        
        null_checks = {
            'dim_tiempo': ['id_tiempo', 'anno', 'trimestre'],
            'dim_empresa': ['id_empresa', 'nombre_empresa'],
            'dim_municipio': ['id_municipio', 'nombre_municipio'],
            'dim_segmento': ['id_segmento', 'nombre_segmento'],
            'dim_tecnologia': ['id_tecnologia', 'nombre_tecnologia'],
            'fact_acceso_internet': ['id_tiempo', 'id_empresa', 'id_municipio', 'id_segmento', 'id_tecnologia', 'num_accesos']
        }
        
        try:
            with self.engine.connect() as conn:
                for table, columns in null_checks.items():
                    for col in columns:
                        result = conn.execute(text(f"SELECT COUNT(*) FROM {table} WHERE {col} IS NULL"))
                        null_count = result.scalar() or 0
                        
                        if null_count == 0:
                            self.log_test(
                                f"Nulls {table}.{col}",
                                "PASS",
                                "No NULL values found"
                            )
                        else:
                            self.log_test(
                                f"Nulls {table}.{col}",
                                "FAIL",
                                f"{null_count} NULL values found"
                            )
        except Exception as e:
            logger.error(f"Error checking nulls: {str(e)}")
            self.log_test("NULL Values", "FAIL", str(e))
    
    def test_data_ranges(self):
        """Test data ranges and constraints"""
        logger.info("\n" + "="*70)
        logger.info("DATA RANGE TESTS")
        logger.info("="*70)
        
        try:
            with self.engine.connect() as conn:
                # Test temporal coverage
                result = conn.execute(text("""
                    SELECT COUNT(DISTINCT anno) as years, 
                           COUNT(DISTINCT (anno, trimestre)) as quarters
                    FROM dim_tiempo
                """))
                years, quarters = result.first()
                
                if quarters == 40:
                    self.log_test(
                        "Temporal Coverage",
                        "PASS",
                        f"{years} years, {quarters} quarters (10 years complete)"
                    )
                else:
                    self.log_test(
                        "Temporal Coverage",
                        "FAIL",
                        f"Expected 40 quarters, found {quarters}"
                    )
                
                # Test num_accesos range
                result = conn.execute(text("""
                    SELECT 
                        MIN(num_accesos) as min_val,
                        MAX(num_accesos) as max_val,
                        COUNT(*) as total,
                        SUM(CASE WHEN num_accesos < 0 THEN 1 ELSE 0 END) as negative
                    FROM fact_acceso_internet
                """))
                min_val, max_val, total, negative = result.first()
                
                if negative == 0:
                    self.log_test(
                        "num_accesos Range",
                        "PASS",
                        f"Min: {min_val}, Max: {max_val:,}, No negative values"
                    )
                else:
                    self.log_test(
                        "num_accesos Range",
                        "WARNING",
                        f"{negative} invalid (negative) values in {total:,} records"
                    )
        except Exception as e:
            logger.error(f"Error checking ranges: {str(e)}")
            self.log_test("Data Ranges", "FAIL", str(e))
    
    def test_sample_queries(self):
        """Test sample analytical queries"""
        logger.info("\n" + "="*70)
        logger.info("SAMPLE QUERY TESTS")
        logger.info("="*70)
        
        try:
            with self.engine.connect() as conn:
                # Query 1: Top 5 companies by access count
                result = conn.execute(text("""
                    SELECT COUNT(*) FROM (
                        SELECT e.nombre_empresa, SUM(f.num_accesos) as total_accesos
                        FROM fact_acceso_internet f
                        JOIN dim_empresa e ON f.id_empresa = e.id_empresa
                        GROUP BY e.nombre_empresa
                        ORDER BY total_accesos DESC
                        LIMIT 5
                    ) q
                """))
                count = result.scalar()
                
                if count == 5:
                    self.log_test(
                        "Top 5 Companies Query",
                        "PASS",
                        "Successfully retrieved top companies by access count"
                    )
                else:
                    self.log_test(
                        "Top 5 Companies Query",
                        "FAIL",
                        f"Expected 5 results, got {count}"
                    )
                
                # Query 2: Temporal trend
                result = conn.execute(text("""
                    SELECT COUNT(*) FROM (
                        SELECT t.anno, SUM(f.num_accesos) as total_accesos
                        FROM fact_acceso_internet f
                        JOIN dim_tiempo t ON f.id_tiempo = t.id_tiempo
                        GROUP BY t.anno
                        ORDER BY t.anno
                    ) q
                """))
                count = result.scalar()
                
                if count > 0:
                    self.log_test(
                        "Temporal Trend Query",
                        "PASS",
                        f"Retrieved {count} years of temporal data"
                    )
                else:
                    self.log_test(
                        "Temporal Trend Query",
                        "FAIL",
                        "No temporal data available"
                    )
                
                # Query 3: Geographic distribution
                result = conn.execute(text("""
                    SELECT COUNT(*) FROM (
                        SELECT m.nombre_municipio, SUM(f.num_accesos) as total_accesos
                        FROM fact_acceso_internet f
                        JOIN dim_municipio m ON f.id_municipio = m.id_municipio
                        GROUP BY m.nombre_municipio
                    ) q
                """))
                count = result.scalar()
                
                if count > 0:
                    self.log_test(
                        "Geographic Distribution Query",
                        "PASS",
                        f"Data available for {count} municipalities"
                    )
                else:
                    self.log_test(
                        "Geographic Distribution Query",
                        "FAIL",
                        "No geographic data available"
                    )
        except Exception as e:
            logger.error(f"Error running sample queries: {str(e)}")
            self.log_test("Sample Queries", "FAIL", str(e))
    
    def run_all_tests(self):
        """Run all validation tests"""
        logger.info("\n" + "="*80)
        logger.info("ETL PIPELINE - PHASE 8: LOAD VALIDATION")
        logger.info("="*80)
        
        self.test_table_exists()
        self.test_row_counts()
        self.test_primary_keys()
        self.test_foreign_keys()
        self.test_null_values()
        self.test_data_ranges()
        self.test_sample_queries()
        
        # Summary
        logger.info("\n" + "="*80)
        logger.info("VALIDATION SUMMARY")
        logger.info("="*80)
        logger.info(f"  Passed:  {self.results['passed']} ✓")
        logger.info(f"  Failed:  {self.results['failed']} ✗")
        logger.info(f"  Warnings: {self.results['warnings']} ⚠️")
        logger.info(f"  Total:   {self.results['passed'] + self.results['failed'] + self.results['warnings']}")
        
        if self.results['failed'] == 0:
            logger.info("\n✅ DATA WAREHOUSE VALIDATION PASSED - READY FOR ANALYTICS")
        else:
            logger.warning(f"\n❌ {self.results['failed']} VALIDATION TESTS FAILED")
        
        logger.info("="*80 + "\n")
        
        return self.results['failed'] == 0

def main():
    """Run load validation"""
    validator = LoadValidator()
    success = validator.run_all_tests()
    return success

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
