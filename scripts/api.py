"""
ETL - Fase Extract
Proyecto: ODS 9 - Industria, Innovación e Infraestructura Digital (Colombia)
Fuentes:
  1. datos.gov.co  - Internet Fijo Accesos por tecnología y segmento  (SODA API)
  2. postdata.gov.co - Accesos de Internet Fijo desde 2017-2T          (descarga directa CSV)
"""
 
import time
import requests
import pandas as pd
from io import StringIO
 
# ─────────────────────────────────────────────
# CONFIGURACIÓN
# ─────────────────────────────────────────────
 
# ① datos.gov.co usa la API SODA (Socrata).
#    El dataset ID se extrae de la URL: /n48w-gutb
#    Endpoint base:  https://www.datos.gov.co/resource/<DATASET_ID>.json
#    Sin app token el límite es ~1 000 req/hora desde IP compartida.
#    Regístrate gratis en https://data.cityofnewyork.us para obtener un token
#    y úsalo también en datos.gov.co (misma plataforma Socrata).
DATOS_GOV_DOMAIN  = "www.datos.gov.co"
DATOS_GOV_DATASET = "n48w-gutb"
SOCRATA_APP_TOKEN = None          # <-- pon tu token aquí si tienes uno, ej: "AbCdEfGhIjKlMnOp"
 
# ② postdata.gov.co expone el CSV completo (~113 MB) por descarga directa.
#    No requiere autenticación.
POSTDATA_CSV_URL  = "https://www.postdata.gov.co/resource/797/download/file"
 
# Tamaño de página para paginación SODA
PAGE_SIZE = 50_000   # máximo permitido por la API v2
 
 
# ─────────────────────────────────────────────
# FUENTE 1: datos.gov.co  (SODA / Socrata)
# ─────────────────────────────────────────────
 
def extract_datos_gov(dataset_id: str,
                      domain: str,
                      app_token: str | None,
                      page_size: int = PAGE_SIZE) -> pd.DataFrame:
    """
    Extrae el dataset completo de datos.gov.co usando paginación SODA.
    Parámetros:
        dataset_id  - ID del dataset en la URL (ej: 'n48w-gutb')
        domain      - Dominio del portal (ej: 'www.datos.gov.co')
        app_token   - Token Socrata opcional (aumenta límite de requests)
        page_size   - Filas por petición (máx. 50 000 en SODA v2)
    Retorna:
        DataFrame con todos los registros del dataset
    """
    base_url = f"https://{domain}/resource/{dataset_id}.json"
 
    headers = {"Accept": "application/json"}
    if app_token:
        headers["X-App-Token"] = app_token
 
    all_records = []
    offset = 0
 
    print(f"[datos.gov.co] Iniciando extracción del dataset {dataset_id} ...")
 
    while True:
        params = {
            "$limit":  page_size,
            "$offset": offset,
            "$order":  ":id"        # orden estable para paginación confiable
        }
 
        response = requests.get(base_url, headers=headers, params=params, timeout=60)
 
        if response.status_code != 200:
            raise RuntimeError(
                f"Error HTTP {response.status_code} en offset {offset}: {response.text}"
            )
 
        batch = response.json()
 
        if not batch:          # respuesta vacía → se acabaron los datos
            break
 
        all_records.extend(batch)
        print(f"  → {len(all_records):,} filas descargadas hasta ahora...")
 
        if len(batch) < page_size:   # última página (incompleta)
            break
 
        offset += page_size
        time.sleep(0.3)              # pausa cortés para no saturar el servidor
 
    df = pd.DataFrame(all_records)
    print(f"[datos.gov.co] Extracción completa: {len(df):,} filas, {len(df.columns)} columnas.\n")
    return df
 
 
# ─────────────────────────────────────────────
# FUENTE 2: postdata.gov.co  (CSV directo)
# ─────────────────────────────────────────────
 
def extract_postdata(url: str) -> pd.DataFrame:
    """
    Descarga el CSV completo de postdata.gov.co en memoria.
    El archivo pesa ~113 MB; se descarga en chunks para mostrar progreso.
    Parámetros:
        url - URL de descarga directa del recurso CSV
    Retorna:
        DataFrame con todos los registros del dataset
    """
    print(f"[postdata.gov.co] Descargando CSV desde {url} ...")
 
    headers = {
        "User-Agent": "ETL-ODS9-Project/1.0"
    }
 
    response = requests.get(url, headers=headers, stream=True, timeout=120)
 
    if response.status_code != 200:
        raise RuntimeError(
            f"Error HTTP {response.status_code}: {response.text[:300]}"
        )
 
    chunks = []
    total_bytes = 0
    for chunk in response.iter_content(chunk_size=1024 * 1024):  # 1 MB chunks
        if chunk:
            chunks.append(chunk)
            total_bytes += len(chunk)
            print(f"  → {total_bytes / 1024 / 1024:.1f} MB descargados...", end="\r")
 
    raw_content = b"".join(chunks)
    print(f"\n  → Descarga completa: {total_bytes / 1024 / 1024:.1f} MB")
 
    # Detectar encoding (la mayoría de fuentes gov colombianas usan utf-8 o latin-1)
    for encoding in ("utf-8", "latin-1", "utf-8-sig"):
        try:
            text = raw_content.decode(encoding)
            df = pd.read_csv(StringIO(text), sep=",", low_memory=False)
            print(f"[postdata.gov.co] Extracción completa: {len(df):,} filas, "
                  f"{len(df.columns)} columnas (encoding: {encoding}).\n")
            return df
        except (UnicodeDecodeError, pd.errors.ParserError):
            continue
 
    raise RuntimeError("No se pudo decodificar el archivo CSV con utf-8 ni latin-1.")
 
 
# ─────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────
 
if __name__ == "__main__":
 
    # ── Extraer fuente 1 ──────────────────────
    df_datos_gov = extract_datos_gov(
        dataset_id=DATOS_GOV_DATASET,
        domain=DATOS_GOV_DOMAIN,
        app_token=SOCRATA_APP_TOKEN,
    )
 
    # ── Extraer fuente 2 ──────────────────────
    df_postdata = extract_postdata(POSTDATA_CSV_URL)
 
    # ── Vista previa ──────────────────────────
    print("=" * 60)
    print("FUENTE 1 — datos.gov.co")
    print(f"  Shape  : {df_datos_gov.shape}")
    print(f"  Columns: {list(df_datos_gov.columns)}")
    print(df_datos_gov.head(3).to_string())
 
    print("\n" + "=" * 60)
    print("FUENTE 2 — postdata.gov.co")
    print(f"  Shape  : {df_postdata.shape}")
    print(f"  Columns: {list(df_postdata.columns)}")
    print(df_postdata.head(3).to_string())
 
    # ── NOTA: Script de referencia - No guarda archivos ───────
    # (Este script es solo demostrativo de cómo se integraría una API)
    # print("\nArchivos raw guardados: raw_datos_gov.csv  |  raw_postdata.csv")