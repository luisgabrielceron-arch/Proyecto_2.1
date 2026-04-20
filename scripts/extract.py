import pandas as pd
import os
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def detect_encoding(file_path):
    """Simple encoding detection."""
    encodings = ['utf-8', 'latin-1', 'cp1252']
    for encoding in encodings:
        try:
            pd.read_csv(file_path, encoding=encoding, nrows=1)
            return encoding
        except UnicodeDecodeError:
            continue
    return 'utf-8' # Default

def extract_data():
    """Extract data from CSV files and unify column names."""
    raw_path = 'data/raw'
    file1 = os.path.join(raw_path, 'Internet_Fijo_Accesos_por_tecnología_y_segmento_20260410.csv')
    file2 = os.path.join(raw_path, 'ACCESOS_INTERNET_FIJO_2_6.csv')

    logging.info("Extracting data from CSV files...")

    # Load File 1 (uses comma)
    enc1 = detect_encoding(file1)
    df1 = pd.read_csv(file1, encoding=enc1, sep=',')
    
    # Standardize column names for df1
    df1.columns = [col.upper().replace('"', '').strip() for col in df1.columns]
    df1 = df1.rename(columns={
        'PROVEEDOR': 'PROVEEDOR',
        'NO DE ACCESOS': 'CANTIDAD_ACCESOS',
        'VELOCIDAD_BAJADA': 'VELOCIDAD_DESCARGA',
        'VELOCIDAD_SUBIDA': 'VELOCIDAD_SUBIDA'
    })

    # Load File 2 (uses semicolon)
    enc2 = detect_encoding(file2)
    df2 = pd.read_csv(file2, encoding=enc2, sep=';')
    
    # Standardize column names for df2
    df2.columns = [col.upper() for col in df2.columns]
    df2 = df2.rename(columns={
        'ANNO': 'AÑO',
        'EMPRESA': 'PROVEEDOR',
        'ACCESOS': 'CANTIDAD_ACCESOS',
        'VELOCIDAD_EFECTIVA_DOWNSTREAM': 'VELOCIDAD_DESCARGA',
        'VELOCIDAD_EFECTIVA_UPSTREAM': 'VELOCIDAD_SUBIDA'
    })

    # Select common columns
    common_cols = [
        'AÑO', 'TRIMESTRE', 'MUNICIPIO', 'DEPARTAMENTO', 
        'PROVEEDOR', 'TECNOLOGIA', 'SEGMENTO', 
        'CANTIDAD_ACCESOS', 'VELOCIDAD_DESCARGA', 'VELOCIDAD_SUBIDA'
    ]
    
    # Ensure columns exist in both or fill with defaults
    for col in common_cols:
        if col not in df1.columns: df1[col] = 'N/A'
        if col not in df2.columns: df2[col] = 'N/A'
        
    df1 = df1[common_cols]
    df2 = df2[common_cols]

    # Combine dataframes
    combined_df = pd.concat([df1, df2], ignore_index=True)
    logging.info(f"Extraction complete. Total rows: {len(combined_df)}")
    
    return combined_df

if __name__ == "__main__":
    df = extract_data()
    print(df.head())
