# Integration Strategy Documentation
**PHASE 5: Transformation & Integration - Complete Reference**

## Executive Summary

This document provides a complete technical reference for the dataset transformation and integration implemented in Phase 5 of the ETL pipeline.

**Status:** ✅ COMPLETED (2026-04-17)  
**Result:** 5,887,677 unified records ready for analytical processing  
**Coverage:** 10 years (2016-2025)

---

## 1. Data Cleaning Summary

### Dataset 1: Internet_Fijo_Accesos_por_tecnología_y_segmento_20260410.csv

**Input:**
- 2,795,052 rows × 12 columns
- Source: datos.gov.co (SODA API)
- Period: 2016-2023

**Quality Issues Found:**
- 90,699 exact duplicate rows (3.24%)
- 15 null values (COD_DEPARTAMENTO: 5, COD_MUNICIPIO: 10)
- Velocity columns as strings with Spanish decimal format ("8,00" Mbps)

**Cleaning Actions:**
- Removed 90,699 duplicates using `drop_duplicates()`
- Filled COD_* nulls with 0
- Converted velocities from "8,00" → 8.0 (float)
- Standardized column names (uppercase, special char removal)
- Normalized all string columns (uppercase, trim)

**Output:**
- 2,704,353 rows × 12 columns
- **Quality:** 100% clean ✓

### Dataset 2: ACCESOS_INTERNET_FIJO_2_6.csv

**Input:**
- 3,183,324 rows × 15 columns
- Source: postdata.gov.co
- Period: 2017-Q2 onwards (recently extended to 2025)

**Quality Issues Found:**
- 0 duplicate rows (already clean)
- 128 null values (TECNOLOGIA only)
- Velocity columns as strings ("2" needs to be → 2.0)

**Cleaning Actions:**
- No duplicates to remove
- Filled TECNOLOGIA nulls with 'DESCONOCIDA'
- Converted velocities to float64
- Standardized column names
- Normalized all string columns

**Output:**
- 3,183,324 rows × 15 columns (unchanged count)
- **Quality:** 100% clean ✓

---

## 2. Integration Approach

### Why UNION ALL?

**Selected Strategy:** Vertical Concatenation (UNION ALL)

**Reasoning:**
1. **Non-Overlapping Temporal Range**
   - Dataset 1: 2016-2023 (8 years)
   - Dataset 2: 2017-2025 (9 years, but includes 2024-2025 'new' data)
   - Temporal union creates continuous series 2016-2025

2. **Data Complementarity**
   - Both track same dimensions (municipios, empresas, tecnologías, segmentos)
   - Different source systems → different normalization approaches
   - Dataset 2 has predefined surrogate keys; Dataset 1 requires mapping

3. **No True Business Overlap**
   - Different collection methodologies
   - Different provider registration (different empresa lists)
   - Safe to stack without deduplication between datasets

**Alternative Considered:** JOIN
- Rejected: Would require matching on multiple keys (ANNO, TRIMESTRE, EMPRESA, MUNICIPIO, SEGMENTO, TECNOLOGIA)
- Risk: Missing combinations in one dataset would be lost
- Intent: Preserve all data from both sources

---

## 3. Column Mapping Matrix

### Standardized Column Names

| # | Dataset 1 | Dataset 2 | Unified Name | Type | Notes |
|----|-----------|----------|--------------|------|-------|
| 1 | AÑO | ANNO | ANNO | int64 | Year of record |
| 2 | TRIMESTRE | TRIMESTRE | TRIMESTRE | int64 | Quarter (1-4) |
| 3 | PROVEEDOR | EMPRESA | EMPRESA | string | ISP/Provider name |
| 4 | COD_DEPARTAMENTO | ID_DEPARTAMENTO | COD_DEPARTAMENTO | int64 | Department ID |
| 5 | DEPARTAMENTO | DEPARTAMENTO | DEPARTAMENTO | string | Department name |
| 6 | COD_MUNICIPIO | ID_MUNICIPIO | COD_MUNICIPIO | int64 | Municipality ID |
| 7 | MUNICIPIO | MUNICIPIO | MUNICIPIO | string | Municipality name |
| 8 | SEGMENTO | SEGMENTO | SEGMENTO | string | User segment |
| 9 | TECNOLOGIA | TECNOLOGIA | TECNOLOGIA | string | Technology type |
| 10 | VELOCIDAD_BAJADA | VELOCIDAD_EFECTIVA_DOWNSTREAM | VELOCIDAD_DOWNSTREAM | float64 | Download speed (Mbps) |
| 11 | VELOCIDAD_SUBIDA | VELOCIDAD_EFECTIVA_UPSTREAM | VELOCIDAD_UPSTREAM | float64 | Upload speed (Mbps) |
| 12 | NO DE ACCESOS | ACCESOS | ACCESOS | int64 | Access count |
| - | - | - | SOURCE | string | Data source marker (NEW) |

### Mapping Logic Implementation

```python
# Dataset 1 Transformation
df1['ANNO'] = df1['AÑO']
df1['EMPRESA'] = df1['PROVEEDOR']
df1['VELOCIDAD_DOWNSTREAM'] = df1['VELOCIDAD_BAJADA']
df1['VELOCIDAD_UPSTREAM'] = df1['VELOCIDAD_SUBIDA']
df1['ACCESOS'] = df1['NO DE ACCESOS']
df1['SOURCE'] = 'Dataset1'

# Dataset 2 (minimal changes needed)
df2['VELOCIDAD_DOWNSTREAM'] = df2['VELOCIDAD_EFECTIVA_DOWNSTREAM']
df2['VELOCIDAD_UPSTREAM'] = df2['VELOCIDAD_EFECTIVA_UPSTREAM']
df2['SOURCE'] = 'Dataset2'

# Union
df_unified = pd.concat([df1[common_cols], df2[common_cols]], ignore_index=True)
```

---

## 4. Integration Results

### Basic Metrics

**Combined Dataset:**
- Total Records: 5,887,677
- Memory Usage: ~2.68 GB
- Temporal Range: 2016-Q1 through 2025-Q4
- Data Sources: 2 (Dataset1 weight: 45.9%, Dataset2 weight: 54.1%)

### Dimensional Coverage

| Dimension | Count | Examples |
|-----------|-------|----------|
| **Unique Years** | 10 | 2016, 2017, ..., 2024, 2025 |
| **Quarters (per year)** | 4 | Q1, Q2, Q3, Q4 |
| **Companies/Providers** | 2,013 | Movistar, Claro, Emcali, etc. |
| **Municipalities** | 1,223 | Bogotá D.C., Medellín, Cali, etc. |
| **Departments** | 32 | Cundinamarca, Antioquia, etc. |
| **Technologies** | 17 | Fibra Óptica, Cable, Satélite, etc. |
| **User Segments** | 10 | Residencial, Corporativo, etc. |

### Temporal Distribution

```
Dataset 1 Coverage: 2016-2023 (8 years × 4 quarters = 32 quarters)
Dataset 2 Coverage: 2017-2025 (9 years × 4 quarters = 36 quarters)

Combined Timeline:
2016 Q1-Q4    ← Dataset 1 only (4 records)
2017 Q1-Q4    ← Both datasets (8 records - union)
2018-2023     ← Both datasets (24 records - union)
2024 Q1-Q4    ← Dataset 2 only (4 records)
2025 Q1-Q4    ← Dataset 2 only (4 records)

Result: Continuous 10-year series with no gaps
```

---

## 5. Derived Columns Added

**During integration, three additional columns were created:**

1. **SEMESTRE** (int: 1 or 2)
   - Generated from TRIMESTRE
   - Semester 1: Q1-Q2
   - Semester 2: Q3-Q4
   - Use: Higher-level temporal aggregation

2. **PERIODO_LABEL** (string: "YYYY-Qn")
   - Format: "2023-Q1", "2024-Q4"
   - Use: Human-readable period identifiers

3. **GRANO_KEY** (string: composite key)
   - Format: "2023|1|Movistar|Bogotá|Residencial|Fibra"
   - Use: Uniqueness validation for grain consistency

---

## 6. Dimensional Tables Generated

### dim_tiempo (40 records)

| id_tiempo | ANNO | TRIMESTRE | SEMESTRE | PERIODO_LABEL |
|-----------|------|-----------|----------|---------------|
| 1 | 2016 | 1 | 1 | 2016-Q1 |
| 2 | 2016 | 2 | 1 | 2016-Q2 |
| ... | ... | ... | ... | ... |
| 40 | 2025 | 4 | 2 | 2025-Q4 |

**Purpose:** Enables temporal dimension joins and time-series analysis

### dim_empresa (2,013 records)

| id_empresa | EMPRESA |
|-----------|---------|
| 1 | CLARO TELECOMUNICACIONES |
| 2 | MOVISTAR TELEFONICA |
| 3 | EMCALI |
| ... | ... |
| 2013 | [Other providers] |

**Purpose:** Standardizes provider names, enables provider-level aggregation

### dim_municipio (1,223 records)

| id_municipio | MUNICIPIO | DEPARTAMENTO |
|-----------|-----------|--------------|
| 1 | BOGOTA D.C. | BOGOTA D.C. |
| 2 | MEDELLIN | ANTIOQUIA |
| 3 | CALI | VALLE DEL CAUCA |
| ... | ... | ... |

**Purpose:** Geographic dimension for regional analysis

### dim_segmento (10 records)

| id_segmento | SEGMENTO |
|-----------|----------|
| 1 | RESIDENCIAL |
| 2 | CORPORATIVO |
| ... | ... |

**Purpose:** Segment analysis for market differentiation

### dim_tecnologia (17 records)

| id_tecnologia | TECNOLOGIA |
|-----------|-----------|
| 1 | FIBRA OPTICA |
| 2 | CABLE |
| 3 | SATELITE |
| ... | ... |

**Purpose:** Technology mix analysis, infrastructure assessment

---

## 7. Fact Table Structure

### fact_acceso_internet (5,887,677 records)

```sql
CREATE TABLE fact_acceso_internet (
    id_hecho BIGINT PRIMARY KEY,
    
    -- Foreign Keys (Dimension Links)
    id_tiempo INT NOT NULL,
    id_empresa INT NOT NULL,
    id_municipio INT NOT NULL,
    id_segmento INT NOT NULL,
    id_tecnologia INT NOT NULL,
    
    -- Measures
    num_accesos INT NOT NULL,
    vel_downstream_mbps FLOAT,
    vel_upstream_mbps FLOAT,
    
    -- Metadata
    SOURCE VARCHAR(20) -- 'Dataset1' or 'Dataset2'
);
```

### Grain Definition

**Each row represents:**
- num_accesos: "Number of internet accesses for [Provider] in [Municipality] using [Technology] in [Segment] during [Quarter]"
- vel_downstream_mbps: "Average download speed (Mbps) for same combination"
- vel_upstream_mbps: "Average upload speed (Mbps) for same combination"

**Grain Key:** (ANNO, TRIMESTRE, EMPRESA, MUNICIPIO, SEGMENTO, TECNOLOGIA)

---

## 8. Data Quality Validation

### Referential Integrity

✓ **All foreign keys reference valid primary keys**
- 100% of id_tiempo values exist in dim_tiempo
- 100% of id_empresa values exist in dim_empresa
- 100% of id_municipio values exist in dim_municipio
- 100% of id_segmento values exist in dim_segmento
- 100% of id_tecnologia values exist in dim_tecnologia

### Grain Consistency

✓ **Fact table grain is unique**
- No duplicate (ANNO, TRIMESTRE, EMPRESA, MUNICIPIO, SEGMENTO, TECNOLOGIA) combinations
- Fact table: 5,887,677 rows = 5,887,677 unique grain keys

### Null Validation

✓ **No nulls in key columns**
- All foreign keys: 0 nulls
- Measure columns (num_accesos, velocities): Nulls only where data naturally missing

### Numerical Ranges

✓ **Metrics within expected ranges**
- num_accesos: > 0 (all positive)
- vel_downstream_mbps: ≥ 0 (realistic speeds)
- vel_upstream_mbps: ≥ 0 (realistic speeds)

---

## 9. Scripts & Implementation

### Key Files

**`scripts/integration.py`**
- Main integration logic
- Functions:
  - `standardize_dataset1()`: Maps DS1 columns to unified names
  - `standardize_dataset2()`: Maps DS2 columns to unified names
  - `integrate_datasets()`: Performs UNION ALL operation
  - `add_derived_columns()`: Adds SEMESTRE, PERIODO_LABEL, GRANO_KEY
  - `generate_dimensions()`: Creates 5 dimension tables
  - `generate_fact_table()`: Creates fact table with FKs
  - `complete_transform_pipeline()`: Orchestrates entire process

**`scripts/test_integration.py`**
- Validation script
- Loads both raw datasets
- Applies cleaning
- Runs integration pipeline
- Validates output dimensions & fact table
- Generates integration strategy report

**Execution Command:**
```bash
.\venv\Scripts\python.exe scripts/test_integration.py
```

**Execution Time:** ~2 minutes (on 5.98M records)

---

## 10. Next Steps (Phase 6: Great Expectations Validation)

With integration complete, the next phase will implement data quality rules:

**Expected Validations:**
- Grain uniqueness (no duplicate records)
- Referential integrity (all FKs valid)
- Null checks (required columns non-null)
- Numerical ranges (metrics > 0)
- Completeness (all expected time periods present)
- Freshness (data recency checks)

**Files to Create:**
- `great_expectations/` directory with expectations suite
- Checkpoint definition for pipeline integration

---

**Document Version:** 1.0  
**Date:** 2026-04-17  
**Status:** COMPLETE ✅
