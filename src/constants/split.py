"""Constantes del split cronológico train/validation/test."""

from src.constants.paths import TEST_PATH, TRAIN_PATH, VALIDATION_PATH

# Proporciones del split (deben sumar 1.0).
TRAIN_RATIO: float = 0.70
VALIDATION_RATIO: float = 0.15
TEST_RATIO: float = 0.15

SPLIT_RATIOS: dict[str, float] = {
    "train": TRAIN_RATIO,
    "validation": VALIDATION_RATIO,
    "test": TEST_RATIO,
}

# Orden cronológico de los conjuntos (train = más antiguo, test = más reciente).
SPLIT_ORDER: tuple[str, ...] = ("train", "validation", "test")

SPLIT_NAMES: dict[str, str] = {
    "train": "train",
    "validation": "validation",
    "test": "test",
}

# Rutas de salida por conjunto (las consume src/split_data.py).
import pathlib

SPLIT_PATHS: dict[str, pathlib.Path] = {
    "train": TRAIN_PATH,
    "validation": VALIDATION_PATH,
    "test": TEST_PATH,
}
