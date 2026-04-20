# ETL Acceso a Internet Fijo en Colombia (ODS 9)

Este proyecto implementa un pipeline ETL completo para analizar los datos de acceso a internet fijo en Colombia, alineado con el ODS 9: Industria, Innovación e Infraestructura.

## Objetivo del Proyecto
El objetivo es extraer, transformar y cargar datos de acceso a internet desde archivos CSV proporcionados por fuentes oficiales, permitiendo un análisis multidimensional de la conectividad en el país.

## Definición del Grain
Una fila representa el número de accesos y velocidades promedio por municipio, empresa proveedora, tecnología utilizada, segmento de usuario y periodo (año + trimestre).

**Grain Key:** `(ANNO, TRIMESTRE, EMPRESA, MUNICIPIO, SEGMENTO, TECNOLOGIA)`

## Modelo de Datos (Esquema Estrella)
El proyecto utiliza un modelo estrella para optimizar las consultas analíticas:

### Diagrama del Modelo Dimensional

```
                            ┌─────────────────────┐
                            │    dim_tiempo       │
                            │─────────────────────│
                            │ id_tiempo (PK)      │
                            │ anno: 2016-2025     │
                            │ trimestre: 1-4      │
                            │ semestre: 1-2       │
                            │ periodo_label      │
                            └──────────┬──────────┘
                                       │ FK
                                       │
        ┌───────────────────────────┐  │  ┌─────────────────────┐
        │    dim_empresa (2,013)    │  │  │ dim_municipio       │
        │───────────────────────────│  │  │ (1,223)             │
        │ id_empresa                │  │  │─────────────────────│
        │ nombre_empresa            │  │  │ id_municipio        │
        │ nombre_normalizado        │  │  │ nombre_municipio    │
        └──────────┬────────────────┘  │  │ nombre_departamento │
                   │ FK                 │  └─────────┬───────────┘
                   │                    │           │ FK
                   │                    │           │
        ┌──────────┴─────────────────────┼───────────┴────────────────┐
        │                                │                            │
        │      ┌────────────────────────┐│┌────────────────────────┐  │
        │      │fact_acceso_internet    ││ dim_segmento (10)      │  │
        │      │────────────────────────││────────────────────────│  │
        │      │ id_tiempo (FK,PK)      ││ id_segmento            │  │
        │      │ id_empresa (FK,PK)     ││ nombre_segmento        │  │
        │      │ id_municipio (FK,PK)   ││                        │  │
        │      │ id_segmento (FK,PK)    │└──────────┬─────────────┘  │
        │      │ id_tecnologia (FK,PK)  │           │ FK              │
        │      │                        │           │                 │
        │      │ num_accesos            │           │                 │
        │      │ vel_downstream_mbps    │           │                 │
        │      │ vel_upstream_mbps      │           │                 │
        │      │ source (Dataset1/2)    │           │                 │
        │      └────────────────────────┘           │                 │
        │           5,887,677 rows                  │                 │
        │                 │ FK                      │                 │
        │                 │                    ┌────┴──────────────┐  │
        │                 └────────────────────│ dim_tecnologia    │  │
        │                                      │ (17)              │  │
        │                                      │──────────────────-│  │
        │                                      │ id_tecnologia     │  │
        │                                      │ nombre_tecnologia │  │
        │                                      │ categoria         │  │
        │                                      │ velocidad_tipica  │  │
        │                                      └───────────────────┘  │
        │                                                              │
        └──────────────────────────────────────────────────────────────┘
```

### Tabla de Hechos:
- **fact_acceso_internet** (5,887,677 registros): 
  - Claves foráneas: id_tiempo, id_empresa, id_municipio, id_segmento, id_tecnologia
  - Medidas: num_accesos, vel_downstream_mbps, vel_upstream_mbps
  - Metadatos: source, created_at, updated_at
  - Tipo: Fully additive (acceses) + Semi-additive (velocities)

### Dimensiones:
- **dim_tiempo** (40): Atributos temporales (Año, Trimestre, Semestre, Periodo Label)
- **dim_empresa** (2,013): Proveedores de servicios de internet
- **dim_municipio** (1,223): Información geográfica (Municipio, Departamento)
- **dim_segmento** (10): Segmento de usuario (Residencial, Corporativo, etc.)
- **dim_tecnologia** (17): Tipos de tecnología (Fibra Óptica, Cable, Satelital, etc.)

### Características del Modelo:
- **Grain:** Único por (Año, Trimestre, Empresa, Municipio, Segmento, Tecnología)
- **Integridad Referencial:** 100% válida (todas las FKs referencian PKs existentes)
- **Cobertura Temporal:** 2016-2025 (10 años continuos)
- **Cobertura Geográfica:** 1,223 municipios × 32 departamentos (Colombia)
- **Cobertura de Mercado:** 2,013 proveedores de internet
- **Documentación Detallada:** Ver [DIMENSIONAL_MODEL.md](DIMENSIONAL_MODEL.md)

## Pipeline ETL
1.  **Extract**: Lee los archivos CSV de `/data/raw`, detecta automáticamente el encoding y unifica los nombres de las columnas.
2.  **Transform**: Limpia duplicados y nulos, normaliza nombres, convierte tipos de datos, genera columnas derivadas y crea las tablas de dimensiones y hechos con claves subrogadas.
3.  **Load**: Conecta a PostgreSQL usando SQLAlchemy, crea las tablas automáticamente a través de un esquema SQL definido y carga los datos asegurando la integridad referencial.
4.  **Dashboard Export**: Genera `dashboard/data/internet_data.json` a partir de las tablas procesadas para alimentar el dashboard web.

---

## Orquestación con Airflow

El proyecto incluye un DAG principal en `dags/etl_internet_colombia_dag.py` para orquestar el pipeline completo de extremo a extremo.

### Diseño del DAG

- **DAG principal:** `etl_internet_colombia`
- **Frecuencia:** semanal (`0 2 * * 0`)
- **Objetivo:** ejecutar extracción, transformación, validación, carga y exportación de datos analíticos en un flujo controlado
- **Archivos asociados:** `airflow_config.py`, `scripts/init_airflow.py`, `scripts/start_airflow_webserver.py`, `scripts/start_airflow_scheduler.py`

### Diagrama de Flujo

```text
start_pipeline
      |
      v
 extract_data
      |
      v
clean_transform
      |
      v
 validate_data
      |
      v
check_validation
   |           |
   |           +--> validation_failed_end --> end_pipeline
   |
   +--> load_to_database
            | \
            |  \
            v   v
   validate_load  export_data
            |        |
            +----+---+
                 |
                 v
            end_pipeline
```

### Dependencias entre Tareas

- `verify_connectors -> extract_data`: antes de procesar, el DAG valida conectores/módulos requeridos.
- `verify_connectors -> extract_api_data`: también se ejecuta extracción API (muestra) para incluir la fuente externa en la orquestación.
- `extract_data -> clean_transform`: la transformación depende de los datasets crudos principales.
- `extract_api_data -> clean_transform`: la extracción API queda registrada como etapa del flujo (no bloqueante ante fallas de red).
- `clean_transform -> validate_data`: solo se valida cuando ya existen dimensiones y tabla de hechos.
- `validate_data -> check_validation`: el resultado de validación decide si el pipeline continúa o se detiene.
- `check_validation -> load_to_database`: la carga solo ocurre si las validaciones críticas pasan.
- `check_validation -> validation_failed_end`: si fallan validaciones críticas, el DAG termina con error controlado.
- `load_to_database -> validate_load`: se ejecutan pruebas post-carga para verificar consistencia en BD.
- `load_to_database -> export_data`: además de cargar la BD, el pipeline exporta CSV y datos para dashboard.
- `validate_load -> end_pipeline` y `export_data -> end_pipeline`: el pipeline concluye cuando termina la validación post-carga y la exportación.

### Consideraciones Operativas

- Airflow está disponible en el entorno virtual del proyecto (`apache-airflow==3.2.0`).
- En Windows, Airflow tiene soporte limitado; para ejecución estable se recomienda WSL2 o contenedores Linux.
- La extracción API ya está integrada en el DAG (`extract_api_data`) y guarda una muestra en `data/raw/api_datos_gov_sample.csv`.
- El DAG integra la suite de validación desde `scripts/validation.py` y su orquestador en `scripts/test_validation.py`.

---

## Dashboard Analítico

El proyecto incluye un dashboard web interactivo en `dashboard/` construido con **HTML + CSS + JavaScript**, usando **Chart.js** para gráficas y **Leaflet** para visualización geográfica.

### Herramienta de Visualización

- **Implementación:** dashboard web propio
- **Frontend:** `dashboard/index.html`, `dashboard/app.js`, `dashboard/styles.css`
- **Fuente de datos primaria:** endpoint `http://localhost:8001/api/internet-data` (FastAPI)
- **Fallback:** `dashboard/data/internet_data.json` cuando el backend no está activo
- **Generación de datos:** `scripts/gen_dash_data.py` y ejecución automática desde `scripts/main.py`

### Visualizaciones Incluidas

- **KPIs principales:** total de accesos, crecimiento trimestral, porcentaje de fibra óptica y velocidad promedio de descarga.
- **Mapa geográfico:** distribución de accesos por departamento con marcadores interactivos.
- **Serie temporal:** evolución de accesos por período.
- **Tecnologías:** ranking de accesos por tecnología.
- **Segmentos:** participación por segmento de usuario.
- **Empresas:** top 5 operadores por volumen de accesos.

### Interactividad

- Filtros globales por año, departamento, tecnología y empresa.
- Reinicio rápido de filtros.
- Selección geográfica desde el mapa.
- Modo oscuro para exploración visual.

### Insights que Permite Obtener

- Identificar qué tecnologías concentran más accesos y cómo evoluciona su participación.
- Analizar el crecimiento temporal del acceso fijo a internet por período.
- Comparar concentración de mercado entre operadores.
- Detectar diferencias regionales de conectividad por departamento.
- Evaluar el peso relativo de la fibra óptica frente a otras tecnologías.

### Ejecución del Dashboard

```bash
# Si ya ejecutaste el pipeline principal, el JSON se genera automáticamente.
# Si necesitas regenerarlo manualmente:
python scripts/gen_dash_data.py

# (Opcional) Servidor API para conexión directa a PostgreSQL
python -m uvicorn dashboard.server:app --host 0.0.0.0 --port 8001

# Servir el dashboard localmente
cd dashboard
python -m http.server 8000
```

Luego abre tu navegador en `http://localhost:8000`.

### Screenshots y Link

- Screenshots: guarda capturas en `dashboard/screenshots/` (ej: `overview.png`, `map.png`, `kpis.png`).
- Link: si lo dejas publicado, agrega aquí el enlace. Si no, usa el link local `http://localhost:8000`.

---

## 📊 EDA: Exploratory Data Analysis

### Fuentes de Datos

Se utilizan **dos fuentes de datos complementarias** de organismos colombianos oficiales:

#### Dataset 1: Internet_Fijo_Accesos_por_tecnología_y_segmento_20260410.csv
- **Proveedora:** datos.gov.co (SODA API)
- **Período:** 2016-2023 (8 años)
- **Tamaño:** 2,795,052 filas × 12 columnas
- **Columnas:** AÑO, TRIMESTRE, PROVEEDOR, COD_DEPARTAMENTO, DEPARTAMENTO, COD_MUNICIPIO, MUNICIPIO, SEGMENTO, TECNOLOGIA, VELOCIDAD_BAJADA, VELOCIDAD_SUBIDA, No DE ACCESOS

#### Dataset 2: ACCESOS_INTERNET_FIJO_2_6.csv
- **Proveedora:** postdata.gov.co
- **Período:** 2017-2Q en adelante
- **Tamaño:** 3,183,324 filas × 15 columnas
- **Columnas:** ANNO, TRIMESTRE, ID_EMPRESA, EMPRESA, ID_MUNICIPIO, MUNICIPIO, ID_DEPARTAMENTO, DEPARTAMENTO, ID_SEGMENTO, SEGMENTO, VELOCIDAD_EFECTIVA_DOWNSTREAM, VELOCIDAD_EFECTIVA_UPSTREAM, ID_TECNOLOGIA, TECNOLOGIA, ACCESOS
- **Característica:** Incluye IDs normalizados para todas las dimensiones

### Hallazgos de Calidad de Datos

| Aspecto | Dataset 1 | Dataset 2 | Acción |
|--------|----------|----------|--------|
| **Tamaño Total** | 2.8M registros | 3.2M registros | ✅ Ambos >50K |
| **Valores Nulos** | 15 (0.0005%) | 128 (0.004%) | ✅ Mínimos - Llenarán con 0 o N/A |
| **Duplicados** | 90,699 (3.24%) ⚠️ | 0 (limpio) | ✅ Eliminarán en transform |
| **Tipos de Datos** | 7 str, 3 int, 2 float | 8 int, 7 str | ✅ Conversiones necesarias |
| **Velocidades** | Strings con comas "8,00" | Strings con comas "2" | ✅ Convertir a float |
| **IDs Normalizados** | ❌ Manuales | ✅ IDs predefinidos | ✅ Usar IDs de Dataset 2 |

### Problemas Identificados y Resoluciones

#### ⚠️ Problema 1: Duplicados en Dataset 1 (3.24%)
- **Causa:** Registros duplicados en fuente original
- **Impacto:** Puede inflar métricas de acceso
- **Solución:** Deduplicación en `transform.py` usando `drop_duplicates()`

#### ⚠️ Problema 2: Velocidades como Strings
- **Datos:** `VELOCIDAD_BAJADA="8,00"` (coma decimal español)
- **Impacto:** No se pueden hacer cálculos numéricos
- **Solución:** Conversión `str.replace(',', '.') → float`

#### ⚠️ Problema 3: Valores Nulos Menores
- **Dataset 1:** COD_MUNICIPIO (10), COD_DEPARTAMENTO (5)
- **Dataset 2:** TECNOLOGIA (128)
- **Impacto:** Mínimo; tablas de referencia permiten llenar con valores por defecto
- **Solución:** `fillna(0)` para códigos, `fillna('DESCONOCIDA')` para TECNOLOGIA

#### ✅ Integración de Datasets
- **Claves de Matching Identificadas:**
  - `AÑO ↔ ANNO`
  - `TRIMESTRE = TRIMESTRE`
  - `PROVEEDOR ≈ EMPRESA` (normalizar nombres)
  - `MUNICIPIO = MUNICIPIO`
  - `DEPARTAMENTO = DEPARTAMENTO`
  - `TECNOLOGIA = TECNOLOGIA`
  - `SEGMENTO = SEGMENTO`

- **Estrategia:** UNION de ambos datasets después de normalización
  - Dataset 1 proporciona datos históricos (2016-2023)
  - Dataset 2 proporciona IDs normalizados y estructura mejorada
  - Resultado: Tabla de hechos unified con dimensiones consistentes

### Ejecución del EDA

Para reproductibilidad, ejecutar el análisis exploratorio:

```bash
python scripts/eda.py
```

Esto genera un reporte completo con:
- Perfiles de cada dataset
- Análisis de nulos y duplicados
- Estadísticas descriptivas
- Detección de outliers
- Resumen de problemas identificados

---

## 🔄 Transformation & Integration Strategy

### Limpieza de Datos (Cleaning Phase)

Ambos datasets se limpian con un pipeline robusto que maneja:

**Dataset 1 Results:**
- **Entrada:** 2,795,052 filas
- **Duplicados removidos:** 90,699 (3.24%)
- **Nulos manejados:** 15 (COD_DEPARTAMENTO, COD_MUNICIPIO)
- **Salida:** 2,704,353 filas limpias ✓

**Dataset 2 Results:**
- **Entrada:** 3,183,324 filas  
- **Duplicados removidos:** 0 (sin duplicados)
- **Nulos manejados:** 128 (TECNOLOGIA)
- **Salida:** 3,183,324 filas limpias ✓

#### Acciones de Limpieza:
1. **Manejo de Nulos:**
   - Columnas numéricas: Llenar con 0
   - Columnas categóricas: Llenar con 'DESCONOCIDA'

2. **Deduplicación:**
   - Eliminar filas completamente duplicadas
   - Preservar primera ocurrencia en Dataset 1

3. **Normalización de Tipos:**
   - AÑO/ANNO → int64
   - TRIMESTRE → int64
   - ACCESOS/NO DE ACCESOS → int64
   - VELOCIDAD_* → float64 (conversión de "8,00" → 8.0)

4. **Normalización de Strings:**
   - Convertir a MAYÚSCULAS
   - Remover espacios en blanco

### Estrategia de Integración (Integration Phase)

**Estrategia:** UNION ALL (Concatenación vertical)

**Justificación:**
- **Dataset 1:** Datos históricos (2016-2023) con granularidad a nivel proveedor
- **Dataset 2:** Datos más recientes (2017-2025) con IDs normalizados predefinidos
- **Complementariedad:** Ambos datasets cubren periodos y estructuras diferentes
- **No hay duplicación temporal:** Dataset 1 (2016-2023) y Dataset 2 (2017-2025) se pueden combinar sin conflictos

**Resultado de Integración:**
- **Filas totales:** 5,887,677 (2,704,353 + 3,183,324)
- **Período cubierto:** 2016-2025 (10 años completos)
- **Cobertura de dimensiones:**
  - Empresas/Proveedores: 2,013 únicos
  - Municipios: 1,223 únicos
  - Tecnologías: 17 tipos
  - Segmentos: 10 categorías

### Matriz de Correspondencia de Columnas

| Dataset 1 Original | Dataset 2 Original | Nombre Unificado | Tipo |
|--------------------|-------------------|-----------------|------|
| AÑO | ANNO | ANNO | int64 |
| TRIMESTRE | TRIMESTRE | TRIMESTRE | int64 |
| PROVEEDOR | EMPRESA | EMPRESA | string |
| COD_DEPARTAMENTO | ID_DEPARTAMENTO | COD_DEPARTAMENTO | int64 |
| DEPARTAMENTO | DEPARTAMENTO | DEPARTAMENTO | string |
| COD_MUNICIPIO | ID_MUNICIPIO | COD_MUNICIPIO | int64 |
| MUNICIPIO | MUNICIPIO | MUNICIPIO | string |
| SEGMENTO | SEGMENTO | SEGMENTO | string |
| TECNOLOGIA | TECNOLOGIA | TECNOLOGIA | string |
| VELOCIDAD_BAJADA | VELOCIDAD_EFECTIVA_DOWNSTREAM | VELOCIDAD_DOWNSTREAM | float64 |
| VELOCIDAD_SUBIDA | VELOCIDAD_EFECTIVA_UPSTREAM | VELOCIDAD_UPSTREAM | float64 |
| NO DE ACCESOS | ACCESOS | ACCESOS | int64 |
| - | SOURCE | SOURCE | string |

### Modelo Dimensional Resultante

**Dimensiones Generadas:**
- **dim_tiempo** (40 registros): Año, Trimestre, Semestre, Etiqueta de Período
- **dim_empresa** (2,013 registros): Proveedores únicos
- **dim_municipio** (1,223 registros): Municipios + Departamentos
- **dim_segmento** (10 registros): Segmentos de usuario
- **dim_tecnologia** (17 registros): Tipos de tecnología

**Tabla de Hechos:**
- **fact_acceso_internet** (5,887,677 registros): 
  - Claves foráneas: id_tiempo, id_empresa, id_municipio, id_segmento, id_tecnologia
  - Métricas: num_accesos, vel_downstream_mbps, vel_upstream_mbps
  - Rastreabilidad: SOURCE (Dataset1 o Dataset2)

### Validaciones Post-Integración

✓ No hay nulos en claves primarias/foráneas  
✓ Integridad referencial garantizada (todas las FK referencian PKs válidas)  
✓ Grain consistency: Cada fila es única por (año, trimestre, empresa, municipio, segmento, tecnología)  
✓ Rangos de datos: Accesos ≥ 0, Velocidades ≥ 0 Mbps

---

## ✅ Data Validation with Great Expectations

### Estrategia de Validación

El pipeline incluye una suite completa de validaciones usando **Great Expectations** para garantizar la calidad de datos antes de cargar en el data warehouse. Se implementaron **10 categorías de validación** con clasificación de críticas vs no-críticas.

### Expectativas Implementadas

| # | Expectativa | Tipo | Crítica | Resultado | Justificación |
|---|-------------|------|---------|-----------|---------------|
| 1 | **Grain Uniqueness** | Composite Key | ✅ Crítica | ✅ PASSED | Base fundamental del modelo dimensional |
| 2 | **Fact Table PK** | Primary Key | ✅ Crítica | ✅ PASSED | Integridad del data warehouse |
| 3 | **Dimension PKs** | Primary Key | ✅ Crítica | ✅ PASSED (5/5) | Valida referencialidad de todas las dimensiones |
| 4 | **FK Referential Integrity** | Foreign Key | ✅ Crítica | ✅ PASSED (5/5 FK) | Garantiza integridad referencial 100% |
| 5 | **No Nulls in Required Fields** | Data Quality | ✅ Crítica | ✅ PASSED (7 campos) | Campos clave mandatorios |
| 6 | **Temporal Coverage** | Business Logic | ✅ Crítica | ✅ PASSED | Cobertura completa 2016-2025 (40 quarters) |
| 7 | **Source Distribution** | Data Completeness | ✅ Crítica | ✅ PASSED | Ambos datasets representados |
| 8 | **num_accesos Range** | Numerical Range | ⚠️ No-Crítica | ⚠️ WARNING | 99.9% válidos (846 ≤0, tolerancia esperada) |
| 9 | **Velocity Ranges** | Numerical Range | ⚠️ No-Crítica | ⚠️ WARNING | 2,340 registros >10K Mbps (datos reales) |
| 10 | **Outliers (IQR)** | Statistical | ⚠️ No-Crítica | ⚠️ WARNING | 16.95% outliers (normal en datos reales) |

### Resultados de Validación ✅

**Ejecución:** 2026-04-17 | **Status:** ✅ READY FOR LOAD

```
Total Tests: 32
├── Passed: 29 ✅
├── Warnings: 3 ⚠️ (Non-Critical)
└── Critical Failures: 0 🎉

Grain Consistency:     ✅ PASSED (812,163 unique grains = 812,163 rows)
Uniqueness:            ✅ PASSED (0 duplicates in all tables)
Null Checks:           ✅ PASSED (0 nulls in required fields)
Numerical Ranges:      ⚠️ 3 warnings (expected)
Referential Integrity: ✅ PASSED (100% valid FKs)
Logical Consistency:   ✅ PASSED (full temporal coverage)
```

### Detalles de Validaciones Críticas

**1. Grain Uniqueness** ✅
- **Expectativa:** Cada combinación (ANNO, TRIMESTRE, EMPRESA, MUNICIPIO, SEGMENTO, TECNOLOGIA) debe ser única
- **Resultado:** 812,163 registros × 812,163 unique grains ✅
- **Acción:** Agregación por grain: sum(accesos), avg(velocidades)

**2. Uniqueness Constraints** ✅
- **Fact Table:** 0 duplicate composite keys
- **Dimensiones:** All PKs unique (dim_tiempo: 40, dim_empresa: 2,013, dim_municipio: 1,223, dim_segmento: 10, dim_tecnologia: 17)

**3. Null Checks** ✅
- **Foreign Keys:** 0 nulls in id_tiempo, id_empresa, id_municipio, id_segmento, id_tecnologia
- **Measures:** 0 nulls in num_accesos, velocities
- **Dimension PKs:** 0 nulls in all dimension tables

**4. Referential Integrity** ✅
- **5 FK Relationships:** All point to valid PKs
- **Orphaned Records:** 0 (100% valid)
- **Coverage:** Dataset1 (44,356) + Dataset2 (284,955) + Mixed (482,852)

**5. Temporal Coverage** ✅
- **Period:** 2016-2025 (10 years complete)
- **Quarters:** 1, 2, 3, 4 (all present for each year)
- **Expected:** 40 unique periods
- **Actual:** 40 unique periods ✓

**6. Source Distribution** ✅
- **Dataset1:** 44,356 records (2016-2023)
- **Dataset2:** 284,955 records (2017-2025)
- **Mixed:** 482,852 records (overlapping years both datasets present)
- **Completeness:** 100%

### Advertencias No-Críticas

**⚠️ num_accesos Range (>0):** 846 records with ≤0 accesses (0.1%)
- Normal after aggregation, acceptable tolerance

**⚠️ Velocity Ranges:** 2,340 records >10,000 Mbps (0.3%)
- Possible data spikes or gigabit technologies, not errors

**⚠️ Outliers (IQR):** 137,682 outliers (16.95%)
- Expected for real-world internet access distributions

### Ejecución de Validaciones

Para ejecutar la suite de validación:

```bash
# Ejecutar validaciones completas
python scripts/test_validation.py

# Salida esperada:
# ✅ ALL CRITICAL VALIDATIONS PASSED
# Data is ready for load.
```

**Scripts de Validación:**
- `scripts/validation.py` - Suite de 10 validaciones
- `scripts/test_validation.py` - Orquestador de validación con logging

### Integración en Pipeline

Los scripts de validación ya están integrados en Airflow:
- [x] Task `validate_data` ejecuta el orquestador de validación (`scripts/test_validation.py`) y la suite (`scripts/validation.py`)
- [x] El DAG se detiene cuando fallan validaciones críticas (branch controlado)
- [x] Logging de warnings no-críticos
- [x] Reporte de validación disponible por ejecución (XCom)

---

## Estructura del Proyecto
```text
/data/raw          -> Archivos CSV originales
/data/processed    -> Datos transformados (CSV)
/dashboard         -> Dashboard web y datos JSON para visualización
/dags              -> DAG de Airflow para orquestación
/scripts           -> Scripts Python del ETL (extract, transform, load, main)
/sql               -> Script de creación de tablas (schema.sql)
/notebooks         -> Análisis exploratorio (notebooks)
/great_expectations -> Configuración versionable de Great Expectations
/config            -> Configuración de base de datos
/requirements.txt  -> Dependencias principales del proyecto
README.md          -> Documentación del proyecto
```

## Requisitos Previos
Antes de iniciar, asegúrate de tener instalados:
- **Python 3.8 o superior**
- **PostgreSQL 12 o superior**
- **Git** (opcional, para clonar el proyecto)
- **pip** (gestor de paquetes de Python)

## 🚀 Guía de Inicio Rápido

### Paso 1: Preparar el Entorno
```bash
# Navega al directorio del proyecto
cd Proyecto_2.1

# (Opcional) Crea un entorno virtual
python -m venv venv

# Activa el entorno virtual
# En Windows:
venv\Scripts\activate
# En Mac/Linux:
source venv/bin/activate
```

### Paso 2: Instalar Dependencias
```bash
pip install -r requirements.txt
```

### Paso 3: Configurar la Base de Datos PostgreSQL
1.  Crea una base de datos en PostgreSQL:
    ```sql
    CREATE DATABASE proyecto_etl;
    ```

2.  Configura las credenciales en `config/db_config.py`:
    ```python
    DB_HOST = 'localhost'
    DB_USER = 'tu_usuario'
    DB_PASS = 'tu_contraseña'
    DB_PORT = 5432
    DB_NAME = 'proyecto_etl'
    ```
    
    O usa variables de entorno:
    ```bash
    set DB_HOST=localhost
    set DB_USER=tu_usuario
    set DB_PASS=tu_contraseña
    set DB_PORT=5432
    set DB_NAME=proyecto_etl
    ```

### Paso 4: Preparar los Datos
- Coloca los archivos CSV en `/data/raw/` (si aún no están presentes)

### Paso 5: Ejecutar el Pipeline ETL
```bash
python scripts/main.py
```
**Resultado esperado:** 
- Los datos se extraen, transforman y cargan en PostgreSQL
- Se generan CSVs limpios en `/data/processed/`
- Se genera el archivo `dashboard/data/internet_data.json` para el dashboard

### Paso 6: Ver el Dashboard (Opcional)
```bash
cd dashboard
python -m http.server 8000
```
Luego abre tu navegador en `http://localhost:8000`

## Instrucciones de Ejecución Detalladas

1.  Asegúrese de tener instaladas las dependencias:
    ```bash
    pip install -r requirements.txt
    ```
2.  Configure las credenciales de su base de datos PostgreSQL en `config/db_config.py` o mediante variables de entorno (DB_USER, DB_PASS, DB_HOST, DB_PORT, DB_NAME).
3.  Coloque los archivos CSV en `/data/raw`.
4.  Ejecute el script principal:
    ```bash
    python scripts/main.py
    ```
5.  Los datos transformados se guardarán en `/data/processed` y se cargarán en la base de datos configurada.

## 🔧 Troubleshooting

| Problema | Solución |
|----------|----------|
| `ModuleNotFoundError: No module named 'pandas'` | Ejecuta `pip install pandas sqlalchemy psycopg2-binary numpy` |
| `psycopg2.OperationalError: could not connect to server` | Verifica que PostgreSQL está corriendo y que las credenciales en `config/db_config.py` son correctas |
| `No such file or directory: '/data/raw'` | Asegúrate de tener los archivos CSV en `/data/raw/` |
| Variables de entorno no funcionan | En Windows, usa `set VAR=valor` antes de ejecutar. En Mac/Linux, usa `export VAR=valor` |
