"""
EDA Script: Exploratory Data Analysis de los datasets raw
Autor: ETL Project
Descripción: Análisis completo de calidad y características de ambos CSVs
"""

import pandas as pd
import numpy as np
import os
from pathlib import Path


def detect_encoding(file_path):
    """Detectar encoding de archivo CSV."""
    encodings = ['utf-8', 'latin-1', 'cp1252', 'iso-8859-1']
    for encoding in encodings:
        try:
            pd.read_csv(file_path, encoding=encoding, nrows=1)
            return encoding
        except (UnicodeDecodeError, Exception):
            continue
    return 'utf-8'


def load_dataset(file_path, sep=','):
    """Cargar dataset con detección automática de encoding."""
    encoding = detect_encoding(file_path)
    print(f"📂 Cargando: {os.path.basename(file_path)}")
    print(f"   Encoding detectado: {encoding}")
    df = pd.read_csv(file_path, encoding=encoding, sep=sep)
    print(f"   ✓ {len(df):,} filas × {len(df.columns)} columnas\n")
    return df


def profile_dataframe(df, name):
    """Generar perfil completo de un DataFrame."""
    print(f"\n{'='*80}")
    print(f"{name}")
    print(f"{'='*80}")
    print(f"\n📊 Dimensiones: {df.shape[0]:,} filas × {df.shape[1]} columnas")
    
    print(f"\n📋 Columnas ({len(df.columns)}): {list(df.columns)}")
    
    print(f"\n🔍 Tipos de datos:")
    print(df.dtypes)
    
    print(f"\n📈 Primeras 3 filas:")
    print(df.head(3).to_string())


def analyze_nulls(df1, df2):
    """Analizar valores nulos."""
    print(f"\n{'='*80}")
    print("ANÁLISIS DE VALORES NULOS")
    print(f"{'='*80}")
    
    print("\n📍 DATASET 1:")
    null_counts_1 = df1.isnull().sum()
    null_pct_1 = (null_counts_1 / len(df1)) * 100
    null_info_1 = pd.DataFrame({
        'Columna': null_counts_1.index,
        'Nulos': null_counts_1.values,
        '% Nulos': null_pct_1.values
    }).sort_values('Nulos', ascending=False)
    
    if (null_info_1['Nulos'] > 0).any():
        print(null_info_1[null_info_1['Nulos'] > 0].to_string(index=False))
    else:
        print("✓ Sin valores nulos")
    print(f"Total nulos: {df1.isnull().sum().sum():,}")
    
    print("\n📍 DATASET 2:")
    null_counts_2 = df2.isnull().sum()
    null_pct_2 = (null_counts_2 / len(df2)) * 100
    null_info_2 = pd.DataFrame({
        'Columna': null_counts_2.index,
        'Nulos': null_counts_2.values,
        '% Nulos': null_pct_2.values
    }).sort_values('Nulos', ascending=False)
    
    if (null_info_2['Nulos'] > 0).any():
        print(null_info_2[null_info_2['Nulos'] > 0].to_string(index=False))
    else:
        print("✓ Sin valores nulos")
    print(f"Total nulos: {df2.isnull().sum().sum():,}")


def analyze_duplicates(df1, df2):
    """Analizar duplicados."""
    print(f"\n{'='*80}")
    print("ANÁLISIS DE DUPLICADOS")
    print(f"{'='*80}")
    
    dup1 = df1.duplicated().sum()
    dup2 = df2.duplicated().sum()
    
    print(f"\n📍 DATASET 1: {dup1:,} duplicados ({(dup1/len(df1)*100):.2f}%)")
    if dup1 > 0:
        print("Primeros duplicados encontrados:")
        print(df1[df1.duplicated(keep=False)].sort_values(by=list(df1.columns)).head(5).to_string())
    else:
        print("✓ Sin duplicados")
    
    print(f"\n📍 DATASET 2: {dup2:,} duplicados ({(dup2/len(df2)*100):.2f}%)")
    if dup2 > 0:
        print("Primeros duplicados encontrados:")
        print(df2[df2.duplicated(keep=False)].sort_values(by=list(df2.columns)).head(5).to_string())
    else:
        print("✓ Sin duplicados")


def analyze_data_types(df1, df2):
    """Analizar tipos de datos."""
    print(f"\n{'='*80}")
    print("ANÁLISIS DE TIPOS DE DATOS")
    print(f"{'='*80}")
    
    print("\n📍 DATASET 1:")
    print(df1.dtypes.value_counts())
    
    print("\n📍 DATASET 2:")
    print(df2.dtypes.value_counts())


def analyze_unique_values(df1, df2):
    """Analizar valores únicos."""
    print(f"\n{'='*80}")
    print("VALORES ÚNICOS POR COLUMNA")
    print(f"{'='*80}")
    
    print("\n📍 DATASET 1:")
    for col in df1.columns:
        unique_count = df1[col].nunique()
        print(f"  {col}: {unique_count} valores únicos", end="")
        if unique_count <= 15:
            print(f" → {sorted(df1[col].unique())}")
        else:
            print()
    
    print("\n📍 DATASET 2:")
    for col in df2.columns:
        unique_count = df2[col].nunique()
        print(f"  {col}: {unique_count} valores únicos", end="")
        if unique_count <= 15:
            print(f" → {sorted(df2[col].unique())}")
        else:
            print()


def analyze_descriptive_stats(df1, df2):
    """Analizar estadísticas descriptivas."""
    print(f"\n{'='*80}")
    print("ESTADÍSTICAS DESCRIPTIVAS - DATASET 1")
    print(f"{'='*80}")
    print(df1.describe(include='all').to_string())
    
    print(f"\n{'='*80}")
    print("ESTADÍSTICAS DESCRIPTIVAS - DATASET 2")
    print(f"{'='*80}")
    print(df2.describe(include='all').to_string())


def detect_outliers(df, column):
    """Detectar outliers usando IQR method."""
    if df[column].dtype in [np.int64, np.float64]:
        Q1 = df[column].quantile(0.25)
        Q3 = df[column].quantile(0.75)
        IQR = Q3 - Q1
        lower = Q1 - 1.5 * IQR
        upper = Q3 + 1.5 * IQR
        outliers = df[(df[column] < lower) | (df[column] > upper)]
        return len(outliers), outliers
    return 0, pd.DataFrame()


def analyze_outliers(df1, df2):
    """Analizar outliers."""
    print(f"\n{'='*80}")
    print("DETECCIÓN DE OUTLIERS")
    print(f"{'='*80}")
    
    print("\n📍 DATASET 1:")
    has_outliers_1 = False
    for col in df1.select_dtypes(include=[np.number]).columns:
        count, outliers = detect_outliers(df1, col)
        if count > 0:
            has_outliers_1 = True
            print(f"  {col}: {count} outliers ({(count/len(df1)*100):.2f}%)")
    if not has_outliers_1:
        print("  ✓ Sin outliers detectados")
    
    print("\n📍 DATASET 2:")
    has_outliers_2 = False
    for col in df2.select_dtypes(include=[np.number]).columns:
        count, outliers = detect_outliers(df2, col)
        if count > 0:
            has_outliers_2 = True
            print(f"  {col}: {count} outliers ({(count/len(df2)*100):.2f}%)")
    if not has_outliers_2:
        print("  ✓ Sin outliers detectados")


def generate_summary(df1, df2):
    """Generar resumen final."""
    print(f"\n{'='*80}")
    print("RESUMEN EJECUTIVO - PROBLEMAS DE CALIDAD IDENTIFICADOS")
    print(f"{'='*80}")
    
    print(f"\n📊 DATASET 1 (Internet_Fijo_Accesos_por_tecnología_y_segmento):")
    print(f"  • Tamaño: {len(df1):,} filas × {len(df1.columns)} columnas")
    print(f"  • Valores nulos: {df1.isnull().sum().sum():,}")
    print(f"  • Filas duplicadas: {df1.duplicated().sum():,}")
    print(f"  • Tipos de datos: {dict(df1.dtypes.value_counts())}")
    
    print(f"\n📊 DATASET 2 (ACCESOS_INTERNET_FIJO_2_6):")
    print(f"  • Tamaño: {len(df2):,} filas × {len(df2.columns)} columnas")
    print(f"  • Valores nulos: {df2.isnull().sum().sum():,}")
    print(f"  • Filas duplicadas: {df2.duplicated().sum():,}")
    print(f"  • Tipos de datos: {dict(df2.dtypes.value_counts())}")
    
    print(f"\n⚠️ PROBLEMAS CRÍTICOS:")
    issues = []
    
    if df1.isnull().sum().sum() > 0:
        issues.append(f"  • Dataset 1: {df1.isnull().sum().sum()} valores nulos")
    if df2.isnull().sum().sum() > 0:
        issues.append(f"  • Dataset 2: {df2.isnull().sum().sum()} valores nulos")
    if df1.duplicated().sum() > 0:
        issues.append(f"  • Dataset 1: {df1.duplicated().sum()} filas duplicadas")
    if df2.duplicated().sum() > 0:
        issues.append(f"  • Dataset 2: {df2.duplicated().sum()} filas duplicadas")
    
    if issues:
        for issue in issues:
            print(issue)
    else:
        print("  ✓ No se identificaron problemas críticos de calidad")
    
    print(f"\n✅ EDA Completado\n")


def main():
    """Función principal."""
    print("\n" + "="*80)
    print("EDA: EXPLORATORY DATA ANALYSIS - Colombian Internet Access Data")
    print("="*80 + "\n")
    
    # Rutas de los archivos
    base_path = Path('data/raw')
    file1 = base_path / 'Internet_Fijo_Accesos_por_tecnología_y_segmento_20260410.csv'
    file2 = base_path / 'ACCESOS_INTERNET_FIJO_2_6.csv'
    
    print(f"📁 Directorio base: {base_path.absolute()}")
    print(f"   Archivo 1 existe: {file1.exists()}")
    print(f"   Archivo 2 existe: {file2.exists()}\n")
    
    # Cargar datasets
    df1 = load_dataset(str(file1), sep=',')
    df2 = load_dataset(str(file2), sep=';')
    
    # Ejecutar análisis
    profile_dataframe(df1, "DATASET 1: Internet_Fijo_Accesos_por_tecnología_y_segmento")
    profile_dataframe(df2, "DATASET 2: ACCESOS_INTERNET_FIJO_2_6")
    
    analyze_nulls(df1, df2)
    analyze_duplicates(df1, df2)
    analyze_data_types(df1, df2)
    analyze_unique_values(df1, df2)
    analyze_descriptive_stats(df1, df2)
    analyze_outliers(df1, df2)
    generate_summary(df1, df2)


if __name__ == "__main__":
    main()
