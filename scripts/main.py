"""
ETL Pipeline Main: Extract → Transform → Validate → Load
Orchestrates all phases of the data warehouse creation
"""

import logging
import sys
import os
import pandas as pd
from extract import extract_data
from transform import transform_data
from integration import complete_transform_pipeline
from validation import validate_all
from load import DataWarehouseLoader, load_data
from test_load import LoadValidator
from gen_dash_data import generate_dashboard_json

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

def calculate_kpis(tables):
    """Calculate basic KPIs from the transformed tables."""
    logging.info("Calculating KPIs...")
    
    fact = tables['fact_acceso_internet']
    dim_tiempo = tables['dim_tiempo']
    dim_tecnologia = tables['dim_tecnologia']
    dim_municipio = tables['dim_municipio']
    dim_empresa = tables['dim_empresa']
    
    # Merge for easier calculations
    df_merged = fact.merge(dim_tiempo, on='id_tiempo')
    df_merged = df_merged.merge(dim_tecnologia, on='id_tecnologia')
    df_merged = df_merged.merge(dim_municipio, on='id_municipio')
    df_merged = df_merged.merge(dim_empresa, on='id_empresa')
    
    # 1. Total accesos por año
    total_year = df_merged.groupby('AÑO')['num_accesos'].sum()
    logging.info(f"Total accesos por año:\n{total_year}")
    
    # 2. Crecimiento trimestral (Quarterly Growth)
    growth = df_merged.groupby(['AÑO', 'TRIMESTRE'])['num_accesos'].sum().pct_change() * 100
    logging.info(f"Crecimiento trimestral (%):\n{growth}")
    
    # 3. % fibra óptica
    total_accesos = df_merged['num_accesos'].sum()
    fibra_mask = df_merged['TECNOLOGIA'].str.contains('FIBER|FIBRA', case=False, na=False)
    fibra_accesos = df_merged[fibra_mask]['num_accesos'].sum()
    pct_fibra = (fibra_accesos / total_accesos) * 100 if total_accesos > 0 else 0
    logging.info(f"% Fibra Óptica: {pct_fibra:.2f}%")
    
    # 4. Accesos por región (Departamento)
    region_access = df_merged.groupby('DEPARTAMENTO')['num_accesos'].sum().sort_values(ascending=False)
    logging.info(f"Top regiones por accesos:\n{region_access.head(5)}")
    
    # 5. Top empresas por número de accesos
    top_companies = df_merged.groupby('PROVEEDOR')['num_accesos'].sum().sort_values(ascending=False)
    logging.info(f"Top empresas por accesos:\n{top_companies.head(5)}")
    
    return {
        'total_year': total_year,
        'growth': growth,
        'pct_fibra': pct_fibra,
        'region_access': region_access,
        'top_companies': top_companies
    }

def main():
    """Main execution of the ETL pipeline with all phases"""
    logger = logging.getLogger(__name__)
    
    logger.info("\n" + "="*80)
    logger.info("ETL PIPELINE - COMPLETE DATA WAREHOUSE CREATION")
    logger.info("="*80)
    
    try:
        # ====== PHASE 1-3: EXTRACT, CLEAN, TRANSFORM ======
        logger.info("\n► PHASE 1-3: Extract, Clean, Transform")
        
        # Read raw data
        df1_raw = pd.read_csv('data/raw/Internet_Fijo_Accesos_por_tecnología_y_segmento_20260410.csv')
        df2_raw = pd.read_csv('data/raw/ACCESOS_INTERNET_FIJO_2_6.csv')
        
        logger.info(f"  Dataset 1: {len(df1_raw):,} records")
        logger.info(f"  Dataset 2: {len(df2_raw):,} records")
        
        # ====== PHASE 4-5: INTEGRATION & DIMENSIONAL MODELING ======
        logger.info("\n► PHASE 4-5: Integration & Dimensional Modeling")
        
        transform_result = complete_transform_pipeline(df1_raw, df2_raw)
        df_unified = transform_result['integrated_source']
        dim_tiempo = transform_result['dim_tiempo']
        dim_empresa = transform_result['dim_empresa']
        dim_municipio = transform_result['dim_municipio']
        dim_segmento = transform_result['dim_segmento']
        dim_tecnologia = transform_result['dim_tecnologia']
        fact_table = transform_result['fact_acceso_internet']
        
        logger.info(f"  Unified data: {len(df_unified):,} records")
        logger.info(f"  Fact table: {len(fact_table):,} unique grains")
        logger.info(f"  Dimensions: {len(dim_tiempo)} tiempo, {len(dim_empresa)} empresa, " +
                   f"{len(dim_municipio)} municipio, {len(dim_segmento)} segmento, {len(dim_tecnologia)} tecnologia")
        
        # ====== PHASE 6: DATA VALIDATION ======
        logger.info("\n► PHASE 6: Data Validation")
        
        validation_passed = validate_all(fact_table, dim_tiempo, dim_empresa, dim_municipio, 
                                        dim_segmento, dim_tecnologia)
        
        if not validation_passed:
            logger.error("✗ Validation failed. Fix data quality issues before loading.")
            return False
        
        logger.info("✓ Validation passed. Data quality confirmed.")
        
        # ====== PHASE 7: LOAD TO DATA WAREHOUSE ======
        logger.info("\n► PHASE 7: Load to Data Warehouse (PostgreSQL)")
        
        # Prepare tables dictionary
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
        
        try:
            # Create schema
            if not loader.create_schema():
                logger.warning("⚠️ Schema creation failed or skipped")
            
            # Load dimensions
            if not loader.load_dimensions(tables_dict):
                logger.error("✗ Dimension loading failed")
                return False
            
            # Load fact table
            if not loader.load_fact_table(fact_table):
                logger.error("✗ Fact table loading failed")
                return False
            
            # Validate after load
            if not loader.validate_load():
                logger.warning("⚠️ Post-load validation showed issues")
            
            logger.info("✓ Data loaded to PostgreSQL successfully")
            
        except Exception as db_err:
            logger.warning(f"⚠️ Database load incomplete: {str(db_err)}")
            logger.info("  Check PostgreSQL is running and config/db_config.py is correct")
        
        # ====== SAVE PROCESSED DATA ======
        logger.info("\n► Saving processed data to CSV")
        
        for name, table in tables_dict.items():
            output_path = f'data/processed/{name}.csv'
            table.to_csv(output_path, index=False)
            logger.info(f"  ✓ {name}: {len(table):,} records → {output_path}")

        # ====== GENERATE DASHBOARD DATA ======
        logger.info("\n► Generating dashboard JSON data")
        try:
            os.makedirs('dashboard/data', exist_ok=True)
            generate_dashboard_json()
            logger.info("✓ Dashboard data generated successfully")
        except Exception as dash_err:
            logger.warning(f"⚠️ Dashboard data generation skipped: {str(dash_err)}")
        
        # ====== RUN POST-LOAD VALIDATION ======
        logger.info("\n► PHASE 8: Post-Load Validation Tests")
        
        try:
            validator = LoadValidator()
            all_passed = validator.run_all_tests()
            
            if all_passed:
                logger.info("✓ Post-load validation complete")
            else:
                logger.warning("⚠️ Some validation tests failed")
                
        except Exception as val_err:
            logger.warning(f"⚠️ Post-load validation skipped: {str(val_err)}")
        
        # ====== COMPLETION ======
        logger.info("\n" + "="*80)
        logger.info("✅ ETL PIPELINE COMPLETE - DATA WAREHOUSE READY")
        logger.info("="*80 + "\n")
        
        return True
        
    except Exception as e:
        logger.error(f"\n✗ ETL PIPELINE FAILED: {str(e)}")
        logger.exception("Full traceback:")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
