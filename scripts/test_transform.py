"""
Validation script for transform.py
Tests the cleaning and transformation pipeline
"""

import pandas as pd
import logging
from pathlib import Path
from transform import (
    load_raw_dataset, clean_data, add_derived_columns,
    generate_dimensions, generate_fact_table, process_dataset
)

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def validate_transform():
    """Test the complete transformation pipeline."""
    
    logging.info("\n" + "="*80)
    logging.info("TRANSFORMATION VALIDATION TEST")
    logging.info("="*80 + "\n")
    
    # Paths
    base_path = Path(__file__).parent.parent / 'data' / 'raw'
    file1 = base_path / 'Internet_Fijo_Accesos_por_tecnología_y_segmento_20260410.csv'
    file2 = base_path / 'ACCESOS_INTERNET_FIJO_2_6.csv'
    
    logging.info(f"Base path: {base_path}")
    logging.info(f"File 1 exists: {file1.exists()}")
    logging.info(f"File 2 exists: {file2.exists()}\n")
    
    # Test Dataset 1
    logging.info("Testing Dataset 1...")
    df1_raw = load_raw_dataset(str(file1), sep=',')
    df1_clean = clean_data(df1_raw, "Dataset 1")
    
    print(f"\nDataset 1 Cleaning Summary:")
    print(f"  Rows: {len(df1_raw):,} → {len(df1_clean):,}")
    print(f"  Duplicates removed: {len(df1_raw) - len(df1_clean):,}")
    print(f"  Columns: {list(df1_clean.columns)}")
    print(f"  Data types:\n{df1_clean.dtypes}")
    
    # Test Dataset 2
    logging.info("\nTesting Dataset 2...")
    df2_raw = load_raw_dataset(str(file2), sep=';')
    df2_clean = clean_data(df2_raw, "Dataset 2")
    
    print(f"\nDataset 2 Cleaning Summary:")
    print(f"  Rows: {len(df2_raw):,} → {len(df2_clean):,}")
    print(f"  Duplicates removed: {len(df2_raw) - len(df2_clean):,}")
    print(f"  Columns: {list(df2_clean.columns)}")
    print(f"  Data types:\n{df2_clean.dtypes}")
    
    # Test transformation
    logging.info("\nTesting transformation on Dataset 1...")
    tables1 = process_dataset(str(file1), "Dataset 1 Full Pipeline", sep=',')
    
    print("\nTransformation Output (Dataset 1):")
    for name, table in tables1.items():
        print(f"  {name}: {len(table):,} rows × {len(table.columns)} columns")
    
    # Validate fact table has no nulls
    fact = tables1['fact_acceso_internet']
    print(f"\nFact Table Validation:")
    print(f"  Nulls: {fact.isnull().sum().sum()}")
    print(f"  Columns: {list(fact.columns)}")
    print(f"  First 3 rows:\n{fact.head(3)}")
    
    logging.info("\n✓ Validation complete")

if __name__ == "__main__":
    validate_transform()
