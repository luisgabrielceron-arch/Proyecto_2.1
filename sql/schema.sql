-- ETL: Internet Access Analysis - Data Warehouse Schema
-- Date: 2026-04-17
-- Database: PostgreSQL
-- Star Schema: 1 Fact Table + 5 Dimension Tables
-- Grain: (ANNO, TRIMESTRE, EMPRESA, MUNICIPIO, SEGMENTO, TECNOLOGIA)

-- ============================================================================
-- DIMENSION TABLES (Load First - Referenced by Fact Table)
-- ============================================================================

-- dim_tiempo: Temporal dimension (40 quarters: 2016-2025)
CREATE TABLE IF NOT EXISTS dim_tiempo (
    id_tiempo SERIAL PRIMARY KEY,
    anno INTEGER NOT NULL,
    trimestre INTEGER NOT NULL CHECK (trimestre >= 1 AND trimestre <= 4),
    semestre INTEGER NOT NULL CHECK (semestre IN (1, 2)),
    periodo_label VARCHAR(10) NOT NULL UNIQUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX idx_dim_tiempo_anno ON dim_tiempo(anno);
CREATE INDEX idx_dim_tiempo_trimestre ON dim_tiempo(trimestre);
CREATE INDEX idx_dim_tiempo_periodo_label ON dim_tiempo(periodo_label);

-- dim_empresa: Provider/Company dimension (2,013 companies)
CREATE TABLE IF NOT EXISTS dim_empresa (
    id_empresa SERIAL PRIMARY KEY,
    empresa VARCHAR(255) NOT NULL UNIQUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX idx_dim_empresa_nombre ON dim_empresa(empresa);

-- dim_municipio: Geographic dimension (1,223 municipalities)
CREATE TABLE IF NOT EXISTS dim_municipio (
    id_municipio SERIAL PRIMARY KEY,
    municipio VARCHAR(100) NOT NULL,
    departamento VARCHAR(100) NOT NULL,
    UNIQUE(municipio, departamento),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX idx_dim_municipio_nombre ON dim_municipio(municipio);
CREATE INDEX idx_dim_municipio_departamento ON dim_municipio(departamento);

-- dim_segmento: User segment dimension (10 segments)
CREATE TABLE IF NOT EXISTS dim_segmento (
    id_segmento SERIAL PRIMARY KEY,
    segmento VARCHAR(100) NOT NULL UNIQUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX idx_dim_segmento_nombre ON dim_segmento(segmento);

-- dim_tecnologia: Technology dimension (17 technologies)
CREATE TABLE IF NOT EXISTS dim_tecnologia (
    id_tecnologia SERIAL PRIMARY KEY,
    tecnologia VARCHAR(100) NOT NULL UNIQUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX idx_dim_tecnologia_nombre ON dim_tecnologia(tecnologia);

-- ============================================================================
-- FACT TABLE (Load Second - After All Dimensions)
-- ============================================================================

-- fact_acceso_internet: Internet access fact table (812,163 grain records)
-- Grain: (anno, trimestre, empresa, municipio, segmento, tecnologia)
CREATE TABLE IF NOT EXISTS fact_acceso_internet (
    id_fact BIGSERIAL PRIMARY KEY,
    
    -- Foreign Keys to Dimensions
    id_tiempo INTEGER NOT NULL REFERENCES dim_tiempo(id_tiempo) ON DELETE RESTRICT,
    id_empresa INTEGER NOT NULL REFERENCES dim_empresa(id_empresa) ON DELETE RESTRICT,
    id_municipio INTEGER NOT NULL REFERENCES dim_municipio(id_municipio) ON DELETE RESTRICT,
    id_segmento INTEGER NOT NULL REFERENCES dim_segmento(id_segmento) ON DELETE RESTRICT,
    id_tecnologia INTEGER NOT NULL REFERENCES dim_tecnologia(id_tecnologia) ON DELETE RESTRICT,
    
    -- Measures (Fully Additive)
    num_accesos BIGINT NOT NULL CHECK (num_accesos >= 0),
    
    -- Semi-Additive Measures (Average Velocities)
    vel_downstream_mbps FLOAT,
    vel_upstream_mbps FLOAT,
    
    -- Metadata
    source VARCHAR(50) NOT NULL,  -- Dataset1, Dataset2, or Dataset1|Dataset2
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    -- Composite Unique Key to enforce grain uniqueness
    UNIQUE(id_tiempo, id_empresa, id_municipio, id_segmento, id_tecnologia)
);

-- Indexes for fact table (common query patterns)
CREATE INDEX idx_fact_id_tiempo ON fact_acceso_internet(id_tiempo);
CREATE INDEX idx_fact_id_empresa ON fact_acceso_internet(id_empresa);
CREATE INDEX idx_fact_id_municipio ON fact_acceso_internet(id_municipio);
CREATE INDEX idx_fact_id_segmento ON fact_acceso_internet(id_segmento);
CREATE INDEX idx_fact_id_tecnologia ON fact_acceso_internet(id_tecnologia);
CREATE INDEX idx_fact_source ON fact_acceso_internet(source);

-- Composite indexes for common queries
CREATE INDEX idx_fact_tiempo_empresa ON fact_acceso_internet(id_tiempo, id_empresa);
CREATE INDEX idx_fact_municipio_segmento ON fact_acceso_internet(id_municipio, id_segmento);
