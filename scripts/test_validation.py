"""
Test script for Great Expectations validation
Executes the complete validation suite on the transformed data
"""

import pandas as pd
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from transform import clean_data, load_raw_dataset
from integration import complete_transform_pipeline
from validation import run_validation_suite


def execute_validation_from_tables(
    fact_table,
    dim_tiempo,
    dim_empresa,
    dim_municipio,
    dim_segmento,
    dim_tecnologia,
):
    """Reusable validation entrypoint for orchestrators (e.g., Airflow DAG)."""
    dim_dict = {
        'dim_tiempo': dim_tiempo,
        'dim_empresa': dim_empresa,
        'dim_municipio': dim_municipio,
        'dim_segmento': dim_segmento,
        'dim_tecnologia': dim_tecnologia,
    }
    return run_validation_suite(fact_table, dim_dict)

def main():
    print("\n" + "="*80)
    print("PHASE 7: DATA VALIDATION WITH GREAT EXPECTATIONS")
    print("="*80 + "\n")
    
    try:
        # Paths
        dataset1_path = Path(__file__).parent.parent / "data" / "raw" / "Internet_Fijo_Accesos_por_tecnología_y_segmento_20260410.csv"
        dataset2_path = Path(__file__).parent.parent / "data" / "raw" / "ACCESOS_INTERNET_FIJO_2_6.csv"
        
        # Load, clean, and transform
        print("► LOADING AND CLEANING DATASETS")
        print("  Dataset 1...", end="")
        df1_raw = load_raw_dataset(dataset1_path, sep=",")
        df1_clean = clean_data(df1_raw, "Dataset1")
        print(f" ✓ ({len(df1_clean):,} rows)")
        
        print("  Dataset 2...", end="")
        df2_raw = load_raw_dataset(dataset2_path, sep=";")
        df2_clean = clean_data(df2_raw, "Dataset2")
        print(f" ✓ ({len(df2_clean):,} rows)")
        
        # Integration & transformation
        print("\n► INTEGRATION & TRANSFORMATION")
        result = complete_transform_pipeline(df1_clean, df2_clean)
        
        # Extract dimensions and fact table
        dim_tiempo = result['dim_tiempo']
        dim_empresa = result['dim_empresa']
        dim_municipio = result['dim_municipio']
        dim_segmento = result['dim_segmento']
        dim_tecnologia = result['dim_tecnologia']
        fact_acceso_internet = result['fact_acceso_internet']
        
        dim_dict = {
            'dim_tiempo': dim_tiempo,
            'dim_empresa': dim_empresa,
            'dim_municipio': dim_municipio,
            'dim_segmento': dim_segmento,
            'dim_tecnologia': dim_tecnologia,
        }
        
        print(f"  Fact table: {len(fact_acceso_internet):,} rows ✓")
        print(f"  Dimensions loaded: 5 tables ✓")
        
        # Run validation suite
        print("\n► RUNNING VALIDATION SUITE")
        print("-"*80)
        
        all_critical_passed, report, results = run_validation_suite(fact_acceso_internet, dim_dict)
        
        # Print report
        print(report)
        
        # Summary
        print("\n► VALIDATION SUMMARY")
        print("-"*80)
        print(f"Critical Failures: {'NONE ✓' if all_critical_passed else 'YES ✗'}")
        
        # Pass/Fail determination
        if all_critical_passed:
            print("\n✅ VALIDATION PASSED - DATA IS READY FOR LOAD")
            print("\nNext steps:")
            print("  1. Review any non-critical warnings")
            print("  2. Proceed to Phase 8: Load to Database")
            print("  3. Tables will be created in PostgreSQL/MySQL")
            sys.exit(0)
        else:
            print("\n❌ VALIDATION FAILED - ADDRESS CRITICAL ISSUES BEFORE LOADING")
            print("\nRequired actions:")
            print("  1. Fix all critical validation failures")
            print("  2. Re-run validation to confirm")
            print("  3. Contact data quality team for support")
            sys.exit(1)
    
    except Exception as e:
        print(f"\n✗ ERROR: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main()
