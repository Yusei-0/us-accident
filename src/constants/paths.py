"""Rutas del proyecto (absolutas, derivadas de la raíz del repositorio)."""

from pathlib import Path

ROOT_DIR: Path = Path(__file__).resolve().parents[2]

DATA_DIR: Path = ROOT_DIR / "data"
RAW_DATA_DIR: Path = DATA_DIR / "raw"
RAW_DATA_GLOB: Path = RAW_DATA_DIR / "data" / "*.parquet"
# Alias conservado por compatibilidad con validate_data.py.
DATA_GLOB: Path = RAW_DATA_GLOB

INTERIM_DIR: Path = DATA_DIR / "interim"
CLEAN_DATASET_PATH: Path = INTERIM_DIR / "us_accidents_clean.parquet"

PROCESSED_DIR: Path = DATA_DIR / "processed"
PROCESSED_GLOB: Path = PROCESSED_DIR / "*.parquet"
TRAIN_PATH: Path = PROCESSED_DIR / "train.parquet"
VALIDATION_PATH: Path = PROCESSED_DIR / "validation.parquet"
TEST_PATH: Path = PROCESSED_DIR / "test.parquet"

REPORTS_DIR: Path = ROOT_DIR / "reports"
# Gráficos del EDA general (dataset crudo, src/inspect/inspect_data.py).
INSPECT_RAW_REPORTS_DIR: Path = REPORTS_DIR / "inspect_raw"
# Gráficos del EDA del dataset procesado (src/inspect/inspect_processed.py).
INSPECT_PROCESSED_REPORTS_DIR: Path = REPORTS_DIR / "inspect_processed"
VALIDATION_REPORT_PATH: Path = REPORTS_DIR / "data_validation.md"
