"""Constantes compartidas del proyecto.

Todos los scripts importan desde aquí en lugar de definir strings/números
mágicos. Para cambiar una ruta, una proporción de split o una lista de
columnas, se modifica un solo sitio.
"""

from src.constants.columns import (
    BOOLEAN_INFRASTRUCTURE_COLUMNS,
    CATEGORICAL_COLUMNS,
    CLEAN_COLUMNS,
    COORD_COLUMNS,
    DROPPED_COLUMNS,
    END_TIME_COLUMN,
    EXPECTED_COLUMNS,
    ID_COLUMN,
    NUMERIC_COLUMNS,
    REASONABLE_RANGES,
    SOLAR_PHASE_COLUMNS,
    START_TIME_COLUMN,
    TARGET_COLUMN,
    VALID_SEVERITY_VALUES,
)
from src.constants.paths import (
    CLEAN_DATASET_PATH,
    DATA_DIR,
    DATA_GLOB,
    INTERIM_DIR,
    PROCESSED_DIR,
    RAW_DATA_DIR,
    RAW_DATA_GLOB,
    REPORTS_DIR,
    ROOT_DIR,
    TEST_PATH,
    TRAIN_PATH,
    VALIDATION_PATH,
    VALIDATION_REPORT_PATH,
)
from src.constants.split import (
    SPLIT_NAMES,
    SPLIT_ORDER,
    SPLIT_RATIOS,
    TEST_RATIO,
    TRAIN_RATIO,
    VALIDATION_RATIO,
)
from src.constants.validation import (
    HIGH_CARDINALITY_THRESHOLD,
    HIGH_NULL_RATIO_THRESHOLD_PCT,
    TOP_CATEGORIES,
)

__all__ = [
    "BOOLEAN_INFRASTRUCTURE_COLUMNS",
    "CATEGORICAL_COLUMNS",
    "CLEAN_COLUMNS",
    "CLEAN_DATASET_PATH",
    "COORD_COLUMNS",
    "DATA_DIR",
    "DATA_GLOB",
    "DROPPED_COLUMNS",
    "END_TIME_COLUMN",
    "EXPECTED_COLUMNS",
    "HIGH_CARDINALITY_THRESHOLD",
    "HIGH_NULL_RATIO_THRESHOLD_PCT",
    "ID_COLUMN",
    "INTERIM_DIR",
    "NUMERIC_COLUMNS",
    "PROCESSED_DIR",
    "RAW_DATA_DIR",
    "RAW_DATA_GLOB",
    "REASONABLE_RANGES",
    "REPORTS_DIR",
    "ROOT_DIR",
    "SOLAR_PHASE_COLUMNS",
    "SPLIT_NAMES",
    "SPLIT_ORDER",
    "SPLIT_RATIOS",
    "START_TIME_COLUMN",
    "TARGET_COLUMN",
    "TEST_PATH",
    "TEST_RATIO",
    "TOP_CATEGORIES",
    "TRAIN_PATH",
    "TRAIN_RATIO",
    "VALIDATION_PATH",
    "VALIDATION_RATIO",
    "VALIDATION_REPORT_PATH",
    "VALID_SEVERITY_VALUES",
]
