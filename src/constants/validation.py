"""Umbrales del informe de validación (src/validate_data.py)."""

# Categorías más frecuentes a mostrar por variable categórica.
TOP_CATEGORIES: int = 10

# Umbral orientativo para marcar una columna categórica como "alta cardinalidad".
HIGH_CARDINALITY_THRESHOLD: int = 1000

# Umbral orientativo para marcar una columna con nulos como "elevada proporción".
HIGH_NULL_RATIO_THRESHOLD_PCT: float = 50.0
