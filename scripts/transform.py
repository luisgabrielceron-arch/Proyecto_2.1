import pandas as pd
import numpy as np
import logging
import os
from pathlib import Path

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler()  # Only console for now
    ]
)

# Create logs directory if it doesn't exist
os.makedirs('../logs', exist_ok=True)

def clean_nulls(df, dataset_name):
    """Handle null values with dataset-specific logic."""
    logging.info(f"[{dataset_name}] Cleaning null values...")
    
    initial_nulls = df.isnull().sum().sum()
    
    # String columns: fill with 'DESCONOCIDA'
    string_cols = df.select_dtypes(include=['object']).columns
    for col in string_cols:
        if df[col].isnull().sum() > 0:
            logging.warning(f"  → {df[col].isnull().sum()} nulls in {col} → Filling with 'DESCONOCIDA'")
            df[col] = df[col].fillna('DESCONOCIDA')
    
    # Numeric columns: fill with 0
    numeric_cols = df.select_dtypes(include=[np.number]).columns
    for col in numeric_cols:
        if df[col].isnull().sum() > 0:
            logging.warning(f"  → {df[col].isnull().sum()} nulls in {col} → Filling with 0")
            df[col] = df[col].fillna(0)
    
    final_nulls = df.isnull().sum().sum()
    logging.info(f"[{dataset_name}] Null values: {initial_nulls} → {final_nulls}")
    
    return df

def clean_duplicates(df, dataset_name):
    """Remove duplicate rows with detailed logging."""
    logging.info(f"[{dataset_name}] Cleaning duplicates...")
    
    initial_rows = len(df)
    df = df.drop_duplicates()
    final_rows = len(df)
    duplicates_removed = initial_rows - final_rows
    
    if duplicates_removed > 0:
        logging.warning(f"  ⚠️ {duplicates_removed:,} duplicates removed ({(duplicates_removed/initial_rows*100):.2f}%)")
    else:
        logging.info(f"  ✓ No duplicates found")
    
    return df

def standardize_column_names(df):
    """Standardize column names to uppercase and remove special characters."""
    logging.info("Standardizing column names...")
    df.columns = df.columns.str.upper().str.replace('"', '').str.strip()
    logging.info(f"  Columns: {list(df.columns)}")
    return df

def normalize_velocities(df):
    """Convert velocity columns from string (comma separator) to float."""
    logging.info("Normalizing velocity columns...")
    
    velocity_cols = [col for col in df.columns if 'VELOCIDAD' in col or 'SPEED' in col or 'DOWNSTREAM' in col or 'UPSTREAM' in col]
    
    for col in velocity_cols:
        if col in df.columns:
            if df[col].dtype == 'object':
                try:
                    # Replace comma with dot for decimal conversion
                    df[col] = df[col].astype(str).str.replace(',', '.')
                    df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0.0)
                    logging.info(f"  ✓ {col}: Converted to float")
                except Exception as e:
                    logging.error(f"  ✗ Error converting {col}: {str(e)}")
            else:
                df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0.0)
    
    return df

def normalize_numeric_columns(df):
    """Convert numeric columns to appropriate types."""
    logging.info("Normalizing numeric columns...")
    
    # Year columns
    year_cols = [col for col in df.columns if 'AÑO' in col or 'ANNO' in col or 'YEAR' in col]
    for col in year_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0).astype(int)
            logging.info(f"  ✓ {col}: Converted to int")
    
    # Quarter columns
    quarter_cols = [col for col in df.columns if 'TRIMESTRE' in col or 'QUARTER' in col]
    for col in quarter_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0).astype(int)
            logging.info(f"  ✓ {col}: Converted to int")
    
    # Access/records count columns
    access_cols = [col for col in df.columns if 'ACCESO' in col or 'ACCESS' in col]
    for col in access_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0).astype(int)
            logging.info(f"  ✓ {col}: Converted to int")
    
    return df

def normalize_string_columns(df):
    """Normalize string columns: uppercase and strip whitespace."""
    logging.info("Normalizing string columns...")
    
    string_cols = df.select_dtypes(include=['object']).columns
    for col in string_cols:
        try:
            df[col] = df[col].astype(str).str.upper().str.strip()
        except Exception as e:
            logging.warning(f"  ⚠️ Could not normalize {col}: {str(e)}")
    
    logging.info(f"  ✓ Normalized {len(string_cols)} string columns")
    return df

def clean_data(df, dataset_name):
    """Complete cleaning pipeline for a dataset."""
    logging.info(f"\n{'='*70}")
    logging.info(f"CLEANING: {dataset_name}")
    logging.info(f"{'='*70}")
    
    logging.info(f"Initial shape: {df.shape[0]:,} rows × {df.shape[1]} columns")
    
    # Step 1: Standardize column names
    df = standardize_column_names(df)
    
    # Step 2: Clean null values
    df = clean_nulls(df, dataset_name)
    
    # Step 3: Remove duplicates
    df = clean_duplicates(df, dataset_name)
    
    # Step 4: Normalize velocities (strings with commas)
    df = normalize_velocities(df)
    
    # Step 5: Convert numeric columns
    df = normalize_numeric_columns(df)
    
    # Step 6: Normalize string columns
    df = normalize_string_columns(df)
    
    logging.info(f"Final shape: {df.shape[0]:,} rows × {df.shape[1]} columns")
    logging.info(f"✓ Cleaning complete for {dataset_name}\n")
    
    return df

def add_derived_columns(df):
    """Add semester and period label."""
    logging.info("Adding derived columns...")
    
    try:
        # Semester derivation (Q1-Q2 = Semester 1, Q3-Q4 = Semester 2)
        if 'TRIMESTRE' in df.columns:
            df['SEMESTRE'] = df['TRIMESTRE'].apply(lambda x: 1 if x <= 2 else 2)
        
        # Period label (Year-Quarter format)
        año_col = 'AÑO' if 'AÑO' in df.columns else 'ANNO'
        if año_col in df.columns and 'TRIMESTRE' in df.columns:
            df['PERIODO_LABEL'] = df[año_col].astype(str) + '-Q' + df['TRIMESTRE'].astype(str)
        
        logging.info(f"  ✓ Added derived columns: SEMESTRE, PERIODO_LABEL")
    except Exception as e:
        logging.error(f"  ✗ Error adding derived columns: {str(e)}")
    
    return df

def rename_columns_for_union(df1, df2):
    """Rename columns to make them compatible for union."""
    logging.info("Preparing columns for dataset union...")
    
    # Dataset 1 column mapping
    df1_rename = {
        'AÑO': 'ANNO',
        'NO DE ACCESOS': 'ACCESOS',
        'PROVEEDOR': 'EMPRESA',
        'VELOCIDAD_BAJADA': 'VELOCIDAD_DOWNSTREAM',
        'VELOCIDAD_SUBIDA': 'VELOCIDAD_UPSTREAM'
    }
    
    for old_col, new_col in df1_rename.items():
        if old_col in df1.columns:
            df1 = df1.rename(columns={old_col: new_col})
    
    # Dataset 2 renaming
    df2_rename = {
        'VELOCIDAD_EFECTIVA_DOWNSTREAM': 'VELOCIDAD_DOWNSTREAM',
        'VELOCIDAD_EFECTIVA_UPSTREAM': 'VELOCIDAD_UPSTREAM'
    }
    
    for old_col, new_col in df2_rename.items():
        if old_col in df2.columns:
            df2 = df2.rename(columns={old_col: new_col})
    
    logging.info("  ✓ Columns renamed for compatibility")
    return df1, df2

def generate_dimensions(df):
    """Create dimension DataFrames with surrogate keys."""
    logging.info("Generating dimensions...")
    
    try:
        # dim_municipio
        dim_municipio = df[['MUNICIPIO', 'DEPARTAMENTO']].drop_duplicates().reset_index(drop=True)
        dim_municipio['id_municipio'] = dim_municipio.index + 1
        logging.info(f"  ✓ dim_municipio: {len(dim_municipio):,} unique municipalities")
        
        # dim_empresa
        dim_empresa = df[['EMPRESA']].drop_duplicates().reset_index(drop=True)
        dim_empresa.columns = ['EMPRESA']
        dim_empresa['id_empresa'] = dim_empresa.index + 1
        logging.info(f"  ✓ dim_empresa: {len(dim_empresa):,} unique companies")
        
        # dim_tecnologia
        dim_tecnologia = df[['TECNOLOGIA']].drop_duplicates().reset_index(drop=True)
        dim_tecnologia.columns = ['TECNOLOGIA']
        dim_tecnologia['id_tecnologia'] = dim_tecnologia.index + 1
        logging.info(f"  ✓ dim_tecnologia: {len(dim_tecnologia):,} unique technologies")
        
        # dim_segmento
        dim_segmento = df[['SEGMENTO']].drop_duplicates().reset_index(drop=True)
        dim_segmento.columns = ['SEGMENTO']
        dim_segmento['id_segmento'] = dim_segmento.index + 1
        logging.info(f"  ✓ dim_segmento: {len(dim_segmento):,} unique segments")
        
        # dim_tiempo (if derived columns exist)
        tiempo_cols = ['ANNO', 'TRIMESTRE']
        if 'SEMESTRE' in df.columns:
            tiempo_cols.append('SEMESTRE')
        if 'PERIODO_LABEL' in df.columns:
            tiempo_cols.append('PERIODO_LABEL')
        
        dim_tiempo = df[tiempo_cols].drop_duplicates().reset_index(drop=True)
        dim_tiempo['id_tiempo'] = dim_tiempo.index + 1
        logging.info(f"  ✓ dim_tiempo: {len(dim_tiempo):,} unique time periods")
        
        return dim_municipio, dim_empresa, dim_tecnologia, dim_segmento, dim_tiempo
    
    except Exception as e:
        logging.error(f"  ✗ Error generating dimensions: {str(e)}")
        raise

def generate_fact_table(df, dim_municipio, dim_empresa, dim_tecnologia, dim_segmento, dim_tiempo):
    """Create fact table with foreign keys."""
    logging.info("Generating fact table...")
    
    try:
        fact = df.copy()
        
        # Merge with dimensions to get IDs
        fact = fact.merge(dim_municipio, on=['MUNICIPIO', 'DEPARTAMENTO'], how='left')
        fact = fact.merge(dim_empresa, on='EMPRESA', how='left')
        fact = fact.merge(dim_tecnologia, on='TECNOLOGIA', how='left')
        fact = fact.merge(dim_segmento, on='SEGMENTO', how='left')
        fact = fact.merge(dim_tiempo, on=['ANNO', 'TRIMESTRE'] + 
                         (['SEMESTRE'] if 'SEMESTRE' in dim_tiempo.columns else []) +
                         (['PERIODO_LABEL'] if 'PERIODO_LABEL' in dim_tiempo.columns else []), 
                         how='left')
        
        # Select columns for the fact table
        fact_cols = ['id_municipio', 'id_empresa', 'id_tecnologia', 'id_segmento', 'id_tiempo']
        metric_cols = ['ACCESOS', 'VELOCIDAD_DOWNSTREAM', 'VELOCIDAD_UPSTREAM']
        
        # Check which metric columns exist
        available_metrics = [col for col in metric_cols if col in fact.columns]
        
        fact_acceso_internet = fact[fact_cols + available_metrics].copy()
        
        fact_acceso_internet = fact_acceso_internet.rename(columns={
            'ACCESOS': 'num_accesos',
            'VELOCIDAD_DOWNSTREAM': 'vel_downstream_mbps',
            'VELOCIDAD_UPSTREAM': 'vel_upstream_mbps'
        })
        
        logging.info(f"  ✓ fact_acceso_internet: {len(fact_acceso_internet):,} records")
        
        return fact_acceso_internet
    
    except Exception as e:
        logging.error(f"  ✗ Error generating fact table: {str(e)}")
        raise

def transform_data(df):
    """Main transformation pipeline for a single dataset."""
    df = add_derived_columns(df)
    
    dims = generate_dimensions(df)
    dim_municipio, dim_empresa, dim_tecnologia, dim_segmento, dim_tiempo = dims
    
    fact_acceso_internet = generate_fact_table(df, *dims)
    
    logging.info("✓ Transformation complete\n")
    
    return {
        'dim_municipio': dim_municipio,
        'dim_empresa': dim_empresa,
        'dim_tecnologia': dim_tecnologia,
        'dim_segmento': dim_segmento,
        'dim_tiempo': dim_tiempo,
        'fact_acceso_internet': fact_acceso_internet
    }

def detect_encoding(file_path):
    """Detect encoding of CSV file."""
    encodings = ['utf-8', 'latin-1', 'cp1252', 'iso-8859-1']
    for encoding in encodings:
        try:
            pd.read_csv(file_path, encoding=encoding, nrows=1)
            return encoding
        except (UnicodeDecodeError, Exception):
            continue
    return 'utf-8'

def load_raw_dataset(file_path, sep=','):
    """Load raw dataset with encoding detection."""
    encoding = detect_encoding(file_path)
    logging.info(f"Loading: {Path(file_path).name} (encoding: {encoding})")
    df = pd.read_csv(file_path, encoding=encoding, sep=sep)
    logging.info(f"  → {len(df):,} rows × {len(df.columns)} columns")
    return df

def process_dataset(file_path, dataset_name, sep=','):
    """Complete pipeline: load → clean → transform."""
    logging.info(f"\n{'='*70}")
    logging.info(f"PROCESSING: {dataset_name}")
    logging.info(f"{'='*70}")
    
    try:
        # Load
        df = load_raw_dataset(file_path, sep=sep)
        
        # Clean
        df = clean_data(df, dataset_name)
        
        # Transform
        tables = transform_data(df)
        
        logging.info(f"✓ {dataset_name} processing complete")
        return tables
    
    except Exception as e:
        logging.error(f"✗ Error processing {dataset_name}: {str(e)}")
        raise

if __name__ == "__main__":
    logging.info("This module is meant to be imported. Use main.py to run the full pipeline.")
