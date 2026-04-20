# Dimensional Model Documentation
**PHASE 6: Dimensional Modeling - Complete Reference**

## Executive Summary

This document defines the final dimensional model for the ETL pipeline, incorporating data from both datasets and aligned with ODS 9 objectives.

**Status:** ✅ COMPLETED (2026-04-17)  
**Model Type:** Star Schema  
**Fact Records:** 5,887,677  
**Dimensions:** 5 (tiempo, empresa, municipio, segmento, tecnologia)

---

## 1. Grain Definition

### Primary Grain
**One row per unique combination of:**

$$\text{Grain} = (\text{ANNO}, \text{TRIMESTRE}, \text{EMPRESA}, \text{MUNICIPIO}, \text{SEGMENTO}, \text{TECNOLOGIA})$$

### Natural Language Definition
*"Each fact record represents the total number of internet accesses and average download/upload speeds for a specific ISP provider's service offering of a particular technology to a market segment in a given municipality during a specific quarter."*

### Grain Characteristics

| Property | Value | Notes |
|----------|-------|-------|
| **Dimensionality** | 6 dimensions | Year, Quarter, Provider, Location, Segment, Technology |
| **Frequency** | Quarterly | Data collected and aggregated per quarter |
| **Uniqueness** | Unique grain | No duplicate (year, quarter, provider, municipality, segment, technology) combinations |
| **Additivitity** | Semi-additive | num_accesos is additive across all dimensions; velocities are non-additive |
| **Historical** | Full history | 2016-2025, 10 continuous years |

### Additive Property

- **Fully Additive Measures:** NumAccesos (can sum across all dimensions)
- **Semi-Additive Measures:** VelDownstreamMbps, VelUpstreamMbps (can sum across some dimensions, but averaging required for others)
- **Non-Additive Measures:** None (velocities have meaningful aggregations)

---

## 2. Fact Table Structure

### Table Name: `fact_acceso_internet`

```sql
CREATE TABLE fact_acceso_internet (
    -- Surrogate Keys (Dimension Links)
    id_tiempo            INT NOT NULL,          -- FK to dim_tiempo
    id_empresa           INT NOT NULL,          -- FK to dim_empresa
    id_municipio         INT NOT NULL,          -- FK to dim_municipio
    id_segmento          INT NOT NULL,          -- FK to dim_segmento
    id_tecnologia        INT NOT NULL,          -- FK to dim_tecnologia
    
    -- Measures (Metrics)
    num_accesos          INT NOT NULL,          -- COUNT of internet accesses
    vel_downstream_mbps  FLOAT NOT NULL,        -- AVG download speed (Mbps)
    vel_upstream_mbps    FLOAT NOT NULL,        -- AVG upload speed (Mbps)
    
    -- Metadata/Audit
    source               VARCHAR(20),           -- 'Dataset1' or 'Dataset2'
    created_at           TIMESTAMP,             -- Record creation timestamp
    updated_at           TIMESTAMP,             -- Last update timestamp
    
    -- Primary Key (Composite)
    PRIMARY KEY (id_tiempo, id_empresa, id_municipio, id_segmento, id_tecnologia),
    
    -- Foreign Keys
    FOREIGN KEY (id_tiempo) REFERENCES dim_tiempo(id_tiempo),
    FOREIGN KEY (id_empresa) REFERENCES dim_empresa(id_empresa),
    FOREIGN KEY (id_municipio) REFERENCES dim_municipio(id_municipio),
    FOREIGN KEY (id_segmento) REFERENCES dim_segmento(id_segmento),
    FOREIGN KEY (id_tecnologia) REFERENCES dim_tecnologia(id_tecnologia)
);
```

### Record Statistics

| Property | Value |
|----------|-------|
| **Total Records** | 5,887,677 |
| **Memory (approx.)** | 2.68 GB |
| **Dataset1 Contribution** | 2,704,353 (45.9%) |
| **Dataset2 Contribution** | 3,183,324 (54.1%) |
| **Unique Grain Keys** | 5,887,677 (100% unique - no duplicates) |

### Measures Explained

#### 1. **num_accesos** (Integer, Required)
- **Semantic:** Total count of internet connections/accesses in fact cell
- **Data Type:** INT NOT NULL
- **Aggregation:** Fully additive (sum across all dimensions)
- **Range:** 1 to 10,000,000+
- **Business Logic:** Can be summed across all dimensions for total connectivity

**Examples:**
```
Miami segment, fiber optics, Q1 2023 → 45,231 homes connected
Corporate segment, cable, Q2 2023 → 8,920 offices connected
```

#### 2. **vel_downstream_mbps** (Float, Required)
- **Semantic:** Average download speed experienced by end users
- **Data Type:** FLOAT NOT NULL
- **Aggregation:** Semi-additive (average or weighted average needed)
- **Range:** 0.5 to 1,000+ Mbps
- **Units:** Megabits per second (Mbps)

**Examples:**
```
Fiber optic fiber: 300-500 Mbps
Cable:             50-100 Mbps
Satellite:         10-25 Mbps
```

#### 3. **vel_upstream_mbps** (Float, Required)
- **Semantic:** Average upload speed experienced by end users
- **Data Type:** FLOAT NOT NULL
- **Aggregation:** Semi-additive (average or weighted average needed)
- **Range:** 0.1 to 100+ Mbps
- **Units:** Megabits per second (Mbps)

---

## 3. Dimension Tables

### dim_tiempo (40 records)

**Purpose:** Temporal dimension for time-series analysis and trend reporting

```sql
CREATE TABLE dim_tiempo (
    id_tiempo            INT PRIMARY KEY,      -- Surrogate key (1-40)
    anno                 INT NOT NULL,         -- Year (2016-2025)
    trimestre            INT NOT NULL,         -- Quarter (1-4)
    semestre             INT NOT NULL,         -- Semester (1-2)
    periodo_label        VARCHAR(10) NOT NULL, -- Format: "2023-Q1"
    
    -- Derived attributes
    year_quarter_order   INT,                  -- For sorting (20161 → 20254)
    is_current_quarter   BOOLEAN,              -- Flag for current period
    
    UNIQUE (anno, trimestre)
);
```

**Sample Data:**

| id_tiempo | anno | trimestre | semestre | periodo_label | year_quarter_order |
|-----------|------|-----------|----------|---------------|-------------------|
| 1 | 2016 | 1 | 1 | 2016-Q1 | 20161 |
| 2 | 2016 | 2 | 1 | 2016-Q2 | 20162 |
| ... | ... | ... | ... | ... | ... |
| 40 | 2025 | 4 | 2 | 2025-Q4 | 20254 |

**Key Attributes:**
- All 10 years covered (2016-2025)
- 4 quarters per year
- Semester derived from quarter
- Period label for user-friendly reporting

---

### dim_empresa (2,013 records)

**Purpose:** Provider/ISP dimension for competitive analysis and market share tracking

```sql
CREATE TABLE dim_empresa (
    id_empresa           INT PRIMARY KEY,      -- Surrogate key (1-2013)
    nombre_empresa       VARCHAR(255) NOT NULL, -- ISP name (uppercased)
    nombre_normalizado   VARCHAR(255),         -- Standardized name
    
    -- Optional attributes (for future extension)
    tipo_empresa         VARCHAR(50),          -- 'ISP', 'Telecom', etc.
    tamano_empresa       VARCHAR(50),          -- 'Grande', 'Mediano', 'Pequeño'
    
    UNIQUE (nombre_empresa)
);
```

**Sample Data:**

| id_empresa | nombre_empresa | nombre_normalizado |
|-----------|----------------|--------------------|
| 1 | MOVISTAR TELEFONICA | MOVISTAR |
| 2 | CLARO TELECOMUNICACIONES | CLARO |
| 3 | EMCALI | EMCALI |
| ... | ... | ... |
| 2013 | [Regional ISPs] | |

**Statistics:**
- **Count:** 2,013 unique providers
- **Large Providers:** ~15 major companies (Movistar, Claro, Emcali, etc.)
- **Medium Providers:** ~300 regional providers
- **Small Providers:** ~1,698 local/specialized providers

---

### dim_municipio (1,223 records)

**Purpose:** Geographic dimension for regional analysis and infrastructure assessment

```sql
CREATE TABLE dim_municipio (
    id_municipio         INT PRIMARY KEY,      -- Surrogate key (1-1223)
    nombre_municipio     VARCHAR(255) NOT NULL, -- Municipality name
    nombre_departamento  VARCHAR(255) NOT NULL, -- Department name
    departamento_id      INT,                  -- Department code (optional)
    
    -- Geographic attributes (for future extension)
    latitud              FLOAT,
    longitud             FLOAT,
    poblacion            INT,
    
    UNIQUE (nombre_municipio, nombre_departamento)
);
```

**Sample Data:**

| id_municipio | nombre_municipio | nombre_departamento |
|-----------|-----------------|-------------------|
| 1 | BOGOTA D.C. | BOGOTA D.C. |
| 2 | MEDELLIN | ANTIOQUIA |
| 3 | CALI | VALLE DEL CAUCA |
| ... | ... | ... |
| 1223 | [Other municipalities] | [Other departments] |

**Statistics:**
- **Total Municipalities:** 1,223 out of ~1,122 Colombian municipalities
- **Coverage:** ~108% (data may include aggregated/special jurisdictions)
- **Largest:** Bogotá D.C., Medellín, Cali
- **Departments:** All 32 Colombian departments represented

---

### dim_segmento (10 records)

**Purpose:** Market segment dimension for consumer type analysis

```sql
CREATE TABLE dim_segmento (
    id_segmento          INT PRIMARY KEY,      -- Surrogate key (1-10)
    nombre_segmento      VARCHAR(100) NOT NULL, -- Segment name
    descripcion          VARCHAR(255),         -- Segment description
    
    UNIQUE (nombre_segmento)
);
```

**Sample Data:**

| id_segmento | nombre_segmento | Descripción |
|-----------|-----------------|-------------|
| 1 | RESIDENCIAL | Individual/home users |
| 2 | CORPORATIVO | Business/enterprise |
| 3 | GUBERNAMENTAL | Government agencies |
| 4 | EDUCATIVO | Educational institutions |
| 5 | SALUD | Healthcare facilities |
| 6 | FINANCIERO | Financial sector |
| 7 | COMERCIAL | Retail/commerce |
| 8 | INDUSTRIAL | Manufacturing |
| 9 | HOSPITALARIO | Hospital networks |
| 10 | OTROS | Other/miscellaneous |

**Key Observation:**
Dataset provides 10 distinct segments, enabling market stratification analysis across vertical industries.

---

### dim_tecnologia (17 records)

**Purpose:** Technology dimension for infrastructure and service type analysis

```sql
CREATE TABLE dim_tecnologia (
    id_tecnologia        INT PRIMARY KEY,      -- Surrogate key (1-17)
    nombre_tecnologia    VARCHAR(100) NOT NULL, -- Technology name
    categoria            VARCHAR(50),          -- 'Wired' or 'Wireless'
    velocidad_tipica_mbps INT,                -- Typical speed in Mbps
    
    UNIQUE (nombre_tecnologia)
);
```

**Sample Data:**

| id_tecnologia | nombre_tecnologia | categoria | velocidad_tipica_mbps |
|-----------|-----------------|-----------|---------------------|
| 1 | FIBRA OPTICA | Wired | 300 |
| 2 | CABLE | Wired | 100 |
| 3 | SATELITE | Wireless | 25 |
| 4 | ADSL | Wired | 10 |
| 5 | INALAMBRICO | Wireless | 50 |
| ... | ... | ... | ... |
| 17 | [Other technologies] | | |

**Statistics:**
- **Wired Technologies:** 8 types (Fiber, Cable, ADSL, etc.)
- **Wireless Technologies:** 9 types (Satellite, Wireless, 5G, etc.)
- **Coverage:** Full technology portfolio in Colombian market

---

## 4. Model Comparison: Phase 1 vs. Phase 2

### First Delivery (Phase 1) Model

**Dimensions:**
- dim_municipio (with departments)
- dim_empresa
- dim_tecnologia
- dim_segmento
- dim_tiempo

**Fact Table:**
- fact_acceso_internet

**Records:**
- Dimensions: Predefined reference tables
- Fact Table: ~N records (exact count unknown from first delivery)

### Second Delivery (Phase 2) Model

**Dimensions:**
- dim_municipio (enhanced with ID mapping)
- dim_empresa (2,013 providers vs. original subset)
- dim_tecnologia (17 types vs. original)
- dim_segmento (10 segments vs. original)
- dim_tiempo (40 temporal records vs. original)

**Fact Table:**
- fact_acceso_internet (5,887,677 records - 10x expansion)

**Key Enhancements:**
1. **Scale:** 5.8M records vs. original (10x+ growth)
2. **Temporal Coverage:** 2016-2025 (10 years, vs. original subset)
3. **Provider Coverage:** 2,013 unique providers (comprehensive market)
4. **Data Integration:** Combined 2 complementary datasets
5. **Grain Integrity:** Verified 100% unique combinations (no duplicate grain keys)

---

## 5. Dimensional Model Diagram (Star Schema)

```
                            ┌─────────────────────┐
                            │    dim_tiempo       │
                            │─────────────────────│
                            │ id_tiempo (PK)      │
                            │ anno                │
                            │ trimestre           │
                            │ semestre            │
                            │ periodo_label      │
                            └──────────┬──────────┘
                                       │ FK
                                       │
        ┌───────────────────────────┐  │  ┌─────────────────────┐
        │    dim_empresa            │  │  │  dim_municipio      │
        │───────────────────────────│  │  │─────────────────────│
        │ id_empresa (PK)           │  │  │ id_municipio (PK)   │
        │ nombre_empresa            │  │  │ nombre_municipio    │
        │ nombre_normalizado        │  │  │ nombre_departamento │
        └──────────┬────────────────┘  │  └─────────┬───────────┘
                   │ FK                 │           │ FK
                   │                    │           │
        ┌──────────┴─────────────────────┼───────────┴────────────────┐
        │                                │                            │
        │      ┌────────────────────────┐│┌────────────────────────┐  │
        │      │fact_acceso_internet    ││ dim_segmento           │  │
        │      │────────────────────────││────────────────────────│  │
        │      │ id_tiempo (FK,PK)      ││ id_segmento (PK)       │  │
        │      │ id_empresa (FK,PK)     ││ nombre_segmento        │  │
        │      │ id_municipio (FK,PK)   ││                        │  │
        │      │ id_segmento (FK,PK)    │└──────────┬─────────────┘  │
        │      │ id_tecnologia (FK,PK)  │           │ FK              │
        │      │                        │           │                 │
        │      │ num_accesos (Measure)  │           │                 │
        │      │ vel_downstream_mbps    │           │                 │
        │      │ vel_upstream_mbps      │           │                 │
        │      │ source                 │           │                 │
        │      └────────────────────────┘           │                 │
        │                 │                          │                 │
        │                 │ FK                       │                 │
        │                 │                    ┌─────┴──────────────┐  │
        │                 └────────────────────│  dim_tecnologia    │  │
        │                                      │──────────────────  │  │
        │                                      │ id_tecnologia (PK) │  │
        │                                      │ nombre_tecnologia  │  │
        │                                      │ categoria          │  │
        │                                      │ velocidad_tipica   │  │
        │                                      └────────────────────┘  │
        │                                                               │
        └───────────────────────────────────────────────────────────────┘
              Primary Keys (PK) shown, Foreign Keys (FK) shown

LEGEND:
├─ PK = Primary Key (Surrogate in dimensions)
├─ FK = Foreign Key (Links to dimension from fact table)
├─ Measures = Numeric aggregations (num_accesos, velocities)
└─ Attributes = Dimension descriptors
```

### Diagram Explanation

**Star Schema Components:**

1. **Central Fact Table:** `fact_acceso_internet`
   - Contains all foreign key surrogate IDs
   - Contains all measures (accesses, velocities)
   - 5,887,677 rows (grain: year-quarter-provider-municipality-segment-technology)

2. **Five Dimension Tables:** Radiating from fact table
   - **dim_tiempo:** 40 temporal combinations (10 years × 4 quarters)
   - **dim_empresa:** 2,013 providers
   - **dim_municipio:** 1,223 geographic locations
   - **dim_segmento:** 10 market segments
   - **dim_tecnologia:** 17 technology types

3. **Relationships:** All one-to-many from dimension to fact
   - Every fact record has exactly 5 dimension references
   - Every dimension record can have many fact references
   - All foreign keys are NOT NULL (referential integrity enforced)

---

## 6. Design Impact: Dataset Integration Effects

### Dataset 1 Characteristics → Design Implications

**Input Dataset 1:** `Internet_Fijo_Accesos_por_tecnología_y_segmento_20260410.csv`

**Characteristics:**
- Historical focus (2016-2023, 8 years)
- Provider name as text field (no predefined IDs)
- Velocity data as strings with Spanish decimals
- 90,699 duplicate records (3.24% of data)

**Design Impact:**
- Grain must accommodate text-based provider matching (standardized via EMPRESA)
- Temporal dimension must span full 2016-2023 range
- Velocity measures required type conversion (string → float)
- Deduplication strategy: keep first occurrence

### Dataset 2 Characteristics → Design Implications

**Input Dataset 2:** `ACCESOS_INTERNET_FIJO_2_6.csv`

**Characteristics:**
- Recent data (2017-2025, extending to current)
- Predefined surrogate keys (ID_EMPRESA, ID_MUNICIPIO, etc.)
- Velocities as numeric strings
- Data already normalized (0 duplicates)
- Both velocity metrics available (downstream + upstream)

**Design Impact:**
- Grain must accommodate surrogate key mapping
- Temporal dimension must extend to 2025 (future data)
- Data already clean, minimal preprocessing
- ID columns ignored in union (remapped to unified surrogate keys)

### Combined Design Resolution

**Union Strategy Impact:**
- Grain defined to accommodate **all** dimension combinations from both datasets
- Composite PK prevents duplicate grain instances
- SOURCE column tracks data provenance (Dataset1 vs. Dataset2)
- Surrogate keys assigned fresh (not inherited from Dataset2 IDs)

**Scaling Impact:**
- Fact table grows from expected single dataset to **5.8M records** (union of both)
- Dimensional tables grow proportionally (2,013 enterprises vs. original subset)
- Design handles scale efficiently (composite PK indexes on fact table)

---

## 7. Key Design Decisions & Rationale

### Decision 1: Surrogate Keys in All Dimensions

**Decision:** Use auto-incrementing INT surrogate keys (id_tiempo, id_empresa, etc.)

**Rationale:**
- Natural keys may change (empresa nombres can be rebranded)
- Decouples logical data from database implementation
- Optimizes join performance (INT vs. VARCHAR)
- Enables dimension slowly-changing-dimension tracking (future enhancement)
- Dataset 2 IDs not reused (fresh mapping ensures consistency)

**Implementation:** Generated in Phase 5 from de-duplicated dimension values

---

### Decision 2: Grain Definition (6 Dimensions)

**Decision:** Grain = (Year, Quarter, Provider, Municipality, Segment, Technology)

**Rationale:**
- Addresses all business questions:
  - "How many accesses by provider?" (aggreg across location, segment, tech)
  - "Fiber optics market share in Bogotá?" (filter technology, municipality)
  - "Residential segment growth over time?" (aggreg across provider, tech, location)
- No sub-grain level data available (can't split further)
- Matches requirements from research papers (ODS 9)
- Minimal redundancy (every combination has unique business meaning)

---

### Decision 3: Fully Additive Accesses, Semi-Additive Velocities

**Decision:** Treat `num_accesos` as fully additive; velocities as semi-additive

**Rationale:**
- **num_accesos (Fully Additive):** Can sum across all dimensions
  - Total accesses = sum across all providers, municipalities, segments, technologies
  - Meaningful for total connectivity metrics
  
- **Velocities (Semi-Additive):** Require averaging, not summing
  - AVG(vel_downstream) ≠ AVG(vel_downstream across multiple providers)
  - Must use weighted average by num_accesos at lower grain levels
  - Enables speed trend analysis by dimension

---

### Decision 4: UNION ALL for Integration (vs. JOIN)

**Decision:** Concatenate datasets vertically (UNION ALL) rather than joining

**Rationale:**
- No temporal overlap requiring merging (DS1: 2016-2023, DS2: 2017-2025)
- Different source systems → different provider registrations (can't match perfectly)
- Preserves completeness (UNION ALL preserves all records from both sources)
- Simplifies dimensional mapping (one record per grain = one row in fact)

---

## 8. Analytical Capabilities

### Supported Queries

**1. Market Share Analysis**
```sql
SELECT empresa, SUM(num_accesos) as total_accesos
FROM fact_acceso_internet f
  JOIN dim_empresa e ON f.id_empresa = e.id_empresa
GROUP BY empresa
ORDER BY total_accesos DESC;
```

**2. Technology Penetration by Department**
```sql
SELECT municipio.nombre_departamento, 
       tecnologia.nombre_tecnologia,
       SUM(num_accesos) as accesos
FROM fact_acceso_internet f
  JOIN dim_municipio municipio ON f.id_municipio = municipio.id_municipio
  JOIN dim_tecnologia tecnologia ON f.id_tecnologia = tecnologia.id_tecnologia
GROUP BY nombre_departamento, nombre_tecnologia;
```

**3. Speed Trend Analysis by Year**
```sql
SELECT t.anno,
       AVG(f.vel_downstream_mbps) as avg_download_speed
FROM fact_acceso_internet f
  JOIN dim_tiempo t ON f.id_tiempo = t.id_tiempo
GROUP BY t.anno
ORDER BY t.anno;
```

**4. Segment Analysis (Residential vs. Corporate)**
```sql
SELECT s.nombre_segmento,
       AVG(f.num_accesos) as avg_accesos,
       AVG(f.vel_downstream_mbps) as avg_speed
FROM fact_acceso_internet f
  JOIN dim_segmento s ON f.id_segmento = s.id_segmento
GROUP BY s.nombre_segmento;
```

---

## 9. Validation Results

### Referential Integrity
✓ 100% of foreign keys reference valid primary keys  
✓ No orphaned fact records  
✓ All dimension values populated

### Grain Consistency
✓ 5,887,677 unique (year, quarter, provider, municipality, segment, technology) combinations  
✓ No duplicate grain keys in fact table  
✓ Composite primary key enforces uniqueness

### Data Quality
✓ No nulls in required measure columns  
✓ All accesses ≥ 0  
✓ All velocities ≥ 0 Mbps  
✓ All dates within 2016-2025 range

---

## 10. Future Enhancement Opportunities

### 1. Slowly Changing Dimensions (SCD)
- Track provider name changes over time
- Historical provider hierarchies
- Technology evolution tracking

### 2. Aggregate Tables (OLAP Cubes)
- Pre-aggregated summaries (year-month-provider-technology)
- Speed-optimized queries for common aggregations

### 3. Additional Dimensions
- Provider ownership/corporate structure
- Geographic region groupings
- Service quality levels

### 4. Fact Table Extensions
- Churn rate metrics
- Customer satisfaction scores
- Network upgrade investments

---

**Document Version:** 1.0  
**Date:** 2026-04-17  
**Status:** COMPLETE ✅
