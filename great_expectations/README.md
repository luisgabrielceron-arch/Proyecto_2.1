# Great Expectations Config

Esta carpeta contiene la configuración base versionable de Great Expectations para el proyecto ETL.

## Contenido

- `great_expectations.yml`: configuración principal.
- `expectations/`: suites de expectativas (versionables).
- `checkpoints/`: checkpoints reutilizables (versionables).
- `uncommitted/`: resultados temporales, validaciones y data docs (no versionar).

## Inicialización rápida

```bash
cd great_expectations
great_expectations init --v3-api
```

Luego ajusta el datasource para apuntar a los CSV procesados o a PostgreSQL, según el flujo de validación que quieras ejecutar.
