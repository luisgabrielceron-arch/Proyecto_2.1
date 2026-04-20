"""
Dashboard API server.
Provides a direct database-backed endpoint for dashboard visualizations.
"""

from pathlib import Path
import json

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from config.db_config import get_engine


app = FastAPI(title="Internet Colombia Dashboard API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/api/internet-data")
def internet_data(
    year: int | None = None,
    departamento: str | None = None,
    tecnologia: str | None = None,
    empresa: str | None = None,
):
    """
    Returns aggregated records for the dashboard from PostgreSQL.
    Fallback to local JSON if DB is unavailable.
    """
    base_query = """
        SELECT
            dt."AÑO" AS "AÑO",
            dt."TRIMESTRE" AS "TRIMESTRE",
            dt."PERIODO_LABEL" AS "PERIODO_LABEL",
            dm."DEPARTAMENTO" AS "DEPARTAMENTO",
            de."PROVEEDOR" AS "PROVEEDOR",
            dtec."TECNOLOGIA" AS "TECNOLOGIA",
            ds."SEGMENTO" AS "SEGMENTO",
            SUM(f.num_accesos) AS num_accesos,
            AVG(f.vel_downstream_mbps) AS vel_downstream_mbps,
            AVG(f.vel_upstream_mbps) AS vel_upstream_mbps
        FROM fact_acceso_internet f
        JOIN dim_tiempo dt ON f.id_tiempo = dt.id_tiempo
        JOIN dim_municipio dm ON f.id_municipio = dm.id_municipio
        JOIN dim_empresa de ON f.id_empresa = de.id_empresa
        JOIN dim_tecnologia dtec ON f.id_tecnologia = dtec.id_tecnologia
        JOIN dim_segmento ds ON f.id_segmento = ds.id_segmento
        WHERE 1=1
    """

    conditions = []
    params = {}

    if year is not None:
        conditions.append('AND dt."AÑO" = :year')
        params["year"] = year
    if departamento:
        conditions.append('AND dm."DEPARTAMENTO" = :departamento')
        params["departamento"] = departamento.upper().strip()
    if tecnologia:
        conditions.append('AND dtec."TECNOLOGIA" = :tecnologia')
        params["tecnologia"] = tecnologia.upper().strip()
    if empresa:
        conditions.append('AND de."PROVEEDOR" = :empresa')
        params["empresa"] = empresa.upper().strip()

    group_by = """
        GROUP BY
            dt."AÑO", dt."TRIMESTRE", dt."PERIODO_LABEL",
            dm."DEPARTAMENTO", de."PROVEEDOR", dtec."TECNOLOGIA", ds."SEGMENTO"
    """

    full_query = base_query + "\n" + "\n".join(conditions) + "\n" + group_by

    try:
        engine = get_engine()
        with engine.connect() as conn:
            rows = conn.execute(text(full_query), params).mappings().all()
        return [dict(row) for row in rows]
    except SQLAlchemyError:
        fallback_path = Path(__file__).parent / "data" / "internet_data.json"
        if fallback_path.exists():
            return json.loads(fallback_path.read_text(encoding="utf-8"))
        raise HTTPException(status_code=500, detail="No database connection and no fallback JSON found")
