# us-accident

Análisis del dataset de accidentes de tráfico en EEUU.

## Uso

Los comandos se definen como entry-points en `[project.scripts]` de
`pyproject.toml` y se ejecutan con `uv run` (crean/sincronizan `.venv` solos):

```powershell
uv sync               # instala dependencias (incl. dev: pytest, ruff)
uv run us-accident    # llama a main:main
uv run download-dataset  # descarga el dataset (ver config/dataset.json) en data/raw/
uv run pytest         # tests
uv run ruff check .   # lint
uv run clean-data     # limpieza inicial: 1 Parquet en data/interim/, sin las
                      # columnas indicadas en src/constants/columns.py y sin duplicados
uv run split-data     # split cronológico 70/15/15 (sin barajar) en data/processed/
```

Para fijar la versión del dataset, pon el SHA completo en
`"revision"` de `config/dataset.json` (con `null` se descarga la revisión
por defecto, `main`). Para añadir un comando nuevo: crea la función en un
módulo e.g. `scripts/mi_script.py` y regístrala en `[project.scripts]`.
