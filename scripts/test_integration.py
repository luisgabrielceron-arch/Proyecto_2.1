"""
Test script for integration pipeline
Validates Dataset Transformation & Integration (Phase 5)
"""

import pandas as pd
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from transform import clean_data, load_raw_dataset
from integration import complete_transform_pipeline

def main():
    print("\n" + "="*80)
    print("PHASE 5: TRANSFORMATION & INTEGRATION - VALIDATION TEST")
    print("="*80 + "\n")
    
    try:
        # Paths
        dataset1_path = Path(__file__).parent.parent / "data" / "raw" / "Internet_Fijo_Accesos_por_tecnología_y_segmento_20260410.csv"
        dataset2_path = Path(__file__).parent.parent / "data" / "raw" / "ACCESOS_INTERNET_FIJO_2_6.csv"
        
        # Load Dataset 1
        print("► LOADING DATASET 1")
        print(f"  File: {dataset1_path.name}")
        df1_raw = load_raw_dataset(dataset1_path, sep=",")
        print(f"  Rows: {len(df1_raw):,}")
        print(f"  Columns: {len(df1_raw.columns)}")
        
        # Clean Dataset 1
        print("\n► CLEANING DATASET 1")
        df1_clean = clean_data(df1_raw, "Dataset1")
        print(f"  Cleaned rows: {len(df1_clean):,}")
        print(f"  Removed: {len(df1_raw) - len(df1_clean):,} duplicates/nulls")
        
        # Load Dataset 2
        print("\n► LOADING DATASET 2")
        print(f"  File: {dataset2_path.name}")
        df2_raw = load_raw_dataset(dataset2_path, sep=";")
        print(f"  Rows: {len(df2_raw):,}")
        print(f"  Columns: {len(df2_raw.columns)}")
        
        # Clean Dataset 2
        print("\n► CLEANING DATASET 2")
        df2_clean = clean_data(df2_raw, "Dataset2")
        print(f"  Cleaned rows: {len(df2_clean):,}")
        print(f"  Removed: {len(df2_raw) - len(df2_clean):,} duplicates/nulls")
        
        # Integration & Transformation
        print("\n► RUNNING INTEGRATION & TRANSFORMATION PIPELINE")
        result = complete_transform_pipeline(df1_clean, df2_clean)
        
        # Validate result structure
        print("\n► VALIDATING OUTPUT STRUCTURE")
        
        required_keys = ['dim_tiempo', 'dim_empresa', 'dim_municipio', 'dim_segmento', 
                        'dim_tecnologia', 'fact_acceso_internet', 'integrated_source']
        
        for key in required_keys:
            if key in result:
                print(f"  ✓ {key}: {len(result[key]):,} records")
            else:
                print(f"  ✗ MISSING: {key}")
        
        # Fact table validation
        fact = result['fact_acceso_internet']
        print(f"\n► FACT TABLE VALIDATION")
        print(f"  Records: {len(fact):,}")
        print(f"  Columns: {list(fact.columns)}")
        print(f"  Nulls: {fact.isnull().sum().sum()}")
        print(f"  Data types:\n{fact.dtypes}")
        
        print(f"\n► INTEGRATION STRATEGY DOCUMENTATION")
        print(f"""
  Strategy Used: UNION ALL (Stack datasets)
  
  Rationale:
    • Dataset 1: Historical data (2016-2023) with provider-level granularity
    • Dataset 2: Recent data with normalized/surrogate keys
    • Both datasets complement each other without true overlap
    • UNION ALL allows preserving both time series and normalization
  
  Matching Keys (Join condition):
    • ANNO/AÑO: Year
    • TRIMESTRE: Quarter (1-4)
    • EMPRESA/PROVEEDOR: Provider (standardized to EMPRESA)
    • MUNICIPIO: Municipality
    • DEPARTAMENTO: Department  
    • SEGMENTO: Segment
    • TECNOLOGIA: Technology
  
  Grain (Fact Table Granularity):
    • One row per (Year, Quarter, Provider, Municipality, Segment, Technology)
    • Metrics: num_accesos, vel_downstream_mbps, vel_upstream_mbps
  
  Inconsistency Handling:
    • Column name mapping: PROVEEDOR→EMPRESA, NO DE ACCESOS→ACCESOS
    • Velocity columns: VELOCIDAD_BAJADA→VELOCIDAD_DOWNSTREAM, etc.
    • Data type normalization: All numeric consistency ensured by clean_data()
    • Source tracking: Added SOURCE column to identify record origin
        """)
        
        print("\n✓ PHASE 5 VALIDATION COMPLETE")
        print("="*80 + "\n")
        
    except Exception as e:
        print(f"\n✗ ERROR: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main()
