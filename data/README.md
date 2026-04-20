## Datos (no incluidos en GitHub)

Este repositorio no incluye los archivos grandes de datos por los límites de tamaño de GitHub.

### Estructura esperada

- `data/raw/`: coloca aquí los CSV crudos.
- `data/processed/`: se genera automáticamente al ejecutar el pipeline.

### Archivos requeridos en `data/raw/`

- `Internet_Fijo_Accesos_por_tecnología_y_segmento_20260410.csv`
- `ACCESOS_INTERNET_FIJO_2_6.csv`

### Ejecución

Con los archivos en `data/raw/`:

```bash
python scripts/main.py
```

El pipeline genera:

- `data/processed/*.csv` (tablas procesadas)
- `dashboard/data/internet_data.json` (datos para el dashboard)
