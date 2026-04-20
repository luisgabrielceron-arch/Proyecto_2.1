import pandas as pd
import json
import os

def generate_dashboard_json():
    # Load processed data
    processed_path = 'data/processed'
    fact = pd.read_csv(os.path.join(processed_path, 'fact_acceso_internet.csv'))
    dim_tiempo = pd.read_csv(os.path.join(processed_path, 'dim_tiempo.csv'))
    dim_tecnologia = pd.read_csv(os.path.join(processed_path, 'dim_tecnologia.csv'))
    dim_municipio = pd.read_csv(os.path.join(processed_path, 'dim_municipio.csv'))
    dim_empresa = pd.read_csv(os.path.join(processed_path, 'dim_empresa.csv'))
    dim_segmento = pd.read_csv(os.path.join(processed_path, 'dim_segmento.csv'))

    # Merge tables
    df = fact.merge(dim_tiempo, on='id_tiempo')
    df = df.merge(dim_tecnologia, on='id_tecnologia')
    df = df.merge(dim_municipio, on='id_municipio')
    df = df.merge(dim_empresa, on='id_empresa')
    df = df.merge(dim_segmento, on='id_segmento')

    # Aggregate data to reduce file size for web
    # Group by all dimensions needed for filters
    agg_df = df.groupby([
        'AÑO', 'TRIMESTRE', 'PERIODO_LABEL', 'DEPARTAMENTO', 
        'PROVEEDOR', 'TECNOLOGIA', 'SEGMENTO'
    ]).agg({
        'num_accesos': 'sum',
        'vel_downstream_mbps': 'mean',
        'vel_upstream_mbps': 'mean'
    }).reset_index()

    # Convert to JSON list of objects
    data_json = agg_df.to_dict(orient='records')
    
    with open('dashboard/data/internet_data.json', 'w', encoding='utf-8') as f:
        json.dump(data_json, f, ensure_ascii=False, indent=2)

    print(f"Generated dashboard/data/internet_data.json with {len(data_json)} records.")

if __name__ == "__main__":
    generate_dashboard_json()
