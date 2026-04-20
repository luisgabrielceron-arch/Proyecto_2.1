"""
Integration module: Merge and transform both datasets into unified analytical tables
"""

import pandas as pd
import numpy as np
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def standardize_dataset1(df):
    """Prepare Dataset 1 for integration."""
    logging.info("Standardizing Dataset 1 for integration...")
    
    df_std = df.copy()
    
    # Rename columns to match Dataset 2 structure
    df_std = df_std.rename(columns={
        'AÑO': 'ANNO',
        'PROVEEDOR': 'EMPRESA',
        'NO DE ACCESOS': 'ACCESOS',
        'VELOCIDAD_BAJADA': 'VELOCIDAD_DOWNSTREAM',
        'VELOCIDAD_SUBIDA': 'VELOCIDAD_UPSTREAM'
    })
    
    # Add version column to track source
    df_std['SOURCE'] = 'Dataset1'
    
    # Ensure all key columns exist
    key_cols = ['ANNO', 'TRIMESTRE', 'EMPRESA', 'MUNICIPIO', 'DEPARTAMENTO', 
                'SEGMENTO', 'TECNOLOGIA', 'ACCESOS', 'VELOCIDAD_DOWNSTREAM', 
                'VELOCIDAD_UPSTREAM', 'SOURCE']
    
    for col in key_cols:
        if col not in df_std.columns:
            logging.warning(f"  ⚠️ Column missing: {col}")
    
    logging.info(f"  ✓ Dataset 1 standardized: {len(df_std):,} rows")
    return df_std

def standardize_dataset2(df):
    """Prepare Dataset 2 for integration."""
    logging.info("Standardizing Dataset 2 for integration...")
    
    df_std = df.copy()
    
    # Rename columns to match Dataset 1 structure
    df_std = df_std.rename(columns={
        'ANNO': 'ANNO',  # Already correct
        'ACCESOS': 'ACCESOS',  # Already correct
        'VELOCIDAD_EFECTIVA_DOWNSTREAM': 'VELOCIDAD_DOWNSTREAM',
        'VELOCIDAD_EFECTIVA_UPSTREAM': 'VELOCIDAD_UPSTREAM'
    })
    
    # Add version column to track source
    df_std['SOURCE'] = 'Dataset2'
    
    # Ensure all key columns exist
    key_cols = ['ANNO', 'TRIMESTRE', 'EMPRESA', 'MUNICIPIO', 'DEPARTAMENTO', 
                'SEGMENTO', 'TECNOLOGIA', 'ACCESOS', 'VELOCIDAD_DOWNSTREAM', 
                'VELOCIDAD_UPSTREAM', 'SOURCE']
    
    for col in key_cols:
        if col not in df_std.columns:
            logging.warning(f"  ⚠️ Column missing: {col}")
    
    logging.info(f"  ✓ Dataset 2 standardized: {len(df_std):,} rows")
    return df_std

def integrate_datasets(df1_clean, df2_clean):
    """
    Merge both datasets into a unified dataset for transformation.
    
    Strategy: UNION ALL (stack datasets)
    Reasoning:
    - Dataset 1: Historical data (2016-2023) with detailed provider info
    - Dataset 2: More recent data with normalized IDs
    - Both cover similar dimensions with different granularity levels
    """
    logging.info("\n" + "="*70)
    logging.info("INTEGRATING DATASETS")
    logging.info("="*70)
    
    try:
        # Standardize both datasets
        df1_std = standardize_dataset1(df1_clean)
        df2_std = standardize_dataset2(df2_clean)
        
        # Select common columns for union
        common_cols = ['ANNO', 'TRIMESTRE', 'EMPRESA', 'MUNICIPIO', 'DEPARTAMENTO', 
                      'SEGMENTO', 'TECNOLOGIA', 'ACCESOS', 'VELOCIDAD_DOWNSTREAM', 
                      'VELOCIDAD_UPSTREAM', 'SOURCE']
        
        # Ensure all columns are in both dataframes
        for col in common_cols:
            if col not in df1_std.columns:
                df1_std[col] = None
            if col not in df2_std.columns:
                df2_std[col] = None
        
        # Select only common columns
        df1_union = df1_std[common_cols]
        df2_union = df2_std[common_cols]
        
        # Union datasets
        df_integrated = pd.concat([df1_union, df2_union], ignore_index=True)
        
        logging.info(f"\nIntegration Results:")
        logging.info(f"  Dataset 1 rows: {len(df1_union):,}")
        logging.info(f"  Dataset 2 rows: {len(df2_union):,}")
        logging.info(f"  Unified dataset: {len(df_integrated):,} rows")
        logging.info(f"  Memory usage: {df_integrated.memory_usage(deep=True).sum() / 1024**2:.2f} MB")
        
        # Validation
        logging.info(f"\nIntegration Validation:")
        logging.info(f"  Years: {sorted(df_integrated['ANNO'].unique())}")
        logging.info(f"  Quarters: {sorted(df_integrated['TRIMESTRE'].unique())}")
        logging.info(f"  Unique companies: {df_integrated['EMPRESA'].nunique()}")
        logging.info(f"  Unique municipalities: {df_integrated['MUNICIPIO'].nunique()}")
        logging.info(f"  Unique technologies: {df_integrated['TECNOLOGIA'].nunique()}")
        logging.info(f"  Unique segments: {df_integrated['SEGMENTO'].nunique()}")
        
        # Temporal coverage
        logging.info(f"\nTemporal Coverage:")
        time_pivot = df_integrated.groupby('SOURCE').agg({'ANNO': ['min', 'max'], 'TRIMESTRE': 'nunique'})
        logging.info(f"\n{time_pivot}")
        
        return df_integrated
    
    except Exception as e:
        logging.error(f"✗ Integration error: {str(e)}")
        raise

def add_derived_columns(df):
    """Add derived time-related columns."""
    logging.info("\nAdding derived columns...")
    
    try:
        # Semester
        df['SEMESTRE'] = df['TRIMESTRE'].apply(lambda x: 1 if x <= 2 else 2)
        
        # Period label
        df['PERIODO_LABEL'] = df['ANNO'].astype(str) + '-Q' + df['TRIMESTRE'].astype(str)
        
        # Composite key for fact table grain
        df['GRANO_KEY'] = (
            df['ANNO'].astype(str) + '|' +
            df['TRIMESTRE'].astype(str) + '|' +
            df['EMPRESA'].astype(str) + '|' +
            df['MUNICIPIO'].astype(str) + '|' +
            df['SEGMENTO'].astype(str) + '|' +
            df['TECNOLOGIA'].astype(str)
        )
        
        logging.info(f"  ✓ Added: SEMESTRE, PERIODO_LABEL, GRANO_KEY")
        return df
    
    except Exception as e:
        logging.error(f"  ✗ Error adding derived columns: {str(e)}")
        raise

def generate_dimensions(df):
    """Generate dimension tables from integrated dataset."""
    logging.info("\n" + "="*70)
    logging.info("GENERATING DIMENSIONS")
    logging.info("="*70)
    
    try:
        # dim_tiempo
        dim_tiempo_data = df[['ANNO', 'TRIMESTRE', 'SEMESTRE', 'PERIODO_LABEL']].drop_duplicates()
        dim_tiempo = dim_tiempo_data.reset_index(drop=True).copy()
        dim_tiempo.insert(0, 'id_tiempo', range(1, len(dim_tiempo) + 1))
        logging.info(f"  ✓ dim_tiempo: {len(dim_tiempo):,} records")
        
        # dim_empresa
        dim_empresa_data = df[['EMPRESA']].drop_duplicates()
        dim_empresa = dim_empresa_data.reset_index(drop=True).copy()
        dim_empresa.insert(0, 'id_empresa', range(1, len(dim_empresa) + 1))
        logging.info(f"  ✓ dim_empresa: {len(dim_empresa):,} records")
        
        # dim_municipio
        dim_municipio_data = df[['MUNICIPIO', 'DEPARTAMENTO']].drop_duplicates()
        dim_municipio = dim_municipio_data.reset_index(drop=True).copy()
        dim_municipio.insert(0, 'id_municipio', range(1, len(dim_municipio) + 1))
        logging.info(f"  ✓ dim_municipio: {len(dim_municipio):,} records")
        
        # dim_segmento
        dim_segmento_data = df[['SEGMENTO']].drop_duplicates()
        dim_segmento = dim_segmento_data.reset_index(drop=True).copy()
        dim_segmento.insert(0, 'id_segmento', range(1, len(dim_segmento) + 1))
        logging.info(f"  ✓ dim_segmento: {len(dim_segmento):,} records")
        
        # dim_tecnologia
        dim_tecnologia_data = df[['TECNOLOGIA']].drop_duplicates()
        dim_tecnologia = dim_tecnologia_data.reset_index(drop=True).copy()
        dim_tecnologia.insert(0, 'id_tecnologia', range(1, len(dim_tecnologia) + 1))
        logging.info(f"  ✓ dim_tecnologia: {len(dim_tecnologia):,} records")
        
        return dim_tiempo, dim_empresa, dim_municipio, dim_segmento, dim_tecnologia
    
    except Exception as e:
        logging.error(f"  ✗ Error generating dimensions: {str(e)}")
        raise

def generate_fact_table(df, dim_tiempo, dim_empresa, dim_municipio, dim_segmento, dim_tecnologia):
    """Generate fact table from integrated data."""
    logging.info("\n" + "="*70)
    logging.info("GENERATING FACT TABLE")
    logging.info("="*70)
    
    try:
        # Aggregate by grain key to ensure uniqueness
        # Grain: (ANNO, TRIMESTRE, EMPRESA, MUNICIPIO, SEGMENTO, TECNOLOGIA)
        grain_cols = ['ANNO', 'TRIMESTRE', 'EMPRESA', 'MUNICIPIO', 'DEPARTAMENTO', 'SEGMENTO', 'TECNOLOGIA']
        
        df_agg = df.groupby(grain_cols, as_index=False).agg({
            'ACCESOS': 'sum',  # Sum total accesses
            'VELOCIDAD_DOWNSTREAM': 'mean',  # Average downstream velocity
            'VELOCIDAD_UPSTREAM': 'mean',  # Average upstream velocity
            'SEMESTRE': 'first',  # Same for all rows in group
            'PERIODO_LABEL': 'first',  # Same for all rows in group
            'SOURCE': lambda x: '|'.join(sorted(x.unique()))  # Track both sources if mixed
        }).reset_index(drop=True)
        
        logging.info(f"  ✓ Aggregated to grain: {len(df_agg):,} unique grains")
        
        fact = df_agg.copy()
        
        # Join with dimensions to get IDs
        fact = fact.merge(dim_tiempo[['id_tiempo', 'ANNO', 'TRIMESTRE', 'SEMESTRE', 'PERIODO_LABEL']], 
                         on=['ANNO', 'TRIMESTRE', 'SEMESTRE', 'PERIODO_LABEL'], how='left')
        fact = fact.merge(dim_empresa[['id_empresa', 'EMPRESA']], on='EMPRESA', how='left')
        fact = fact.merge(dim_municipio[['id_municipio', 'MUNICIPIO', 'DEPARTAMENTO']], 
                         on=['MUNICIPIO', 'DEPARTAMENTO'], how='left')
        fact = fact.merge(dim_segmento[['id_segmento', 'SEGMENTO']], on='SEGMENTO', how='left')
        fact = fact.merge(dim_tecnologia[['id_tecnologia', 'TECNOLOGIA']], on='TECNOLOGIA', how='left')
        
        # Create fact table with proper columns
        fact_acceso_internet = pd.DataFrame({
            'id_tiempo': fact['id_tiempo'],
            'id_empresa': fact['id_empresa'],
            'id_municipio': fact['id_municipio'],
            'id_segmento': fact['id_segmento'],
            'id_tecnologia': fact['id_tecnologia'],
            'num_accesos': fact['ACCESOS'],
            'vel_downstream_mbps': fact['VELOCIDAD_DOWNSTREAM'],
            'vel_upstream_mbps': fact['VELOCIDAD_UPSTREAM'],
            'source': fact['SOURCE'],
        })
        
        # Validate
        logging.info(f"  ✓ Fact table: {len(fact_acceso_internet):,} records")
        logging.info(f"  Nulls in keys: {fact_acceso_internet[['id_tiempo', 'id_empresa', 'id_municipio', 'id_segmento', 'id_tecnologia']].isnull().sum().sum()}")
        logging.info(f"  Data sources: {fact_acceso_internet['source'].value_counts().to_dict()}")
        
        return fact_acceso_internet
    
    except Exception as e:
        logging.error(f"  ✗ Error generating fact table: {str(e)}")
        raise

def complete_transform_pipeline(df1_clean, df2_clean):
    """Complete transformation and integration pipeline."""
    logging.info("\n" + "="*80)
    logging.info("COMPLETE TRANSFORMATION & INTEGRATION PIPELINE")
    logging.info("="*80 + "\n")
    
    try:
        # 1. Integrate datasets
        df_integrated = integrate_datasets(df1_clean, df2_clean)
        
        # 2. Add derived columns
        df_integrated = add_derived_columns(df_integrated)
        
        # 3. Generate dimensions
        dims = generate_dimensions(df_integrated)
        dim_tiempo, dim_empresa, dim_municipio, dim_segmento, dim_tecnologia = dims
        
        # 4. Generate fact table
        fact_acceso_internet = generate_fact_table(df_integrated, *dims)
        
        logging.info("\n✓ TRANSFORMATION & INTEGRATION COMPLETE\n")
        
        return {
            'dim_tiempo': dim_tiempo,
            'dim_empresa': dim_empresa,
            'dim_municipio': dim_municipio,
            'dim_segmento': dim_segmento,
            'dim_tecnologia': dim_tecnologia,
            'fact_acceso_internet': fact_acceso_internet,
            'integrated_source': df_integrated
        }
    
    except Exception as e:
        logging.error(f"✗ Pipeline error: {str(e)}")
        raise

if __name__ == "__main__":
    logging.info("This module is meant to be imported. Use main.py to run the complete pipeline.")
