"""Split cronológico train/validation/test del dataset limpio.

Lee data/interim/us_accidents_clean.parquet, lo ordena por Start_Time
(ascendente) SIN barajar y lo divide por posición:

    train       70 %  (los registros más antiguos)
    validation  15 %  (los siguientes)
    test        15 %  (los más recientes)

Salidas (un Parquet por conjunto, también ordenados cronológicamente):

    data/processed/train.parquet
    data/processed/validation.parquet
    data/processed/test.parquet

El corte se hace por número de fila (no por fecha), para respetar
exactamente las proporciones. No se modifica ningún valor.

Uso (desde la raíz del proyecto):

    uv run split-data
    # equivale a:
    uv run python src/split_data.py
"""

from __future__ import annotations

import logging
import sys
from dataclasses import dataclass
from pathlib import Path

import duckdb

from src.constants import (
    CLEAN_COLUMNS,
    CLEAN_DATASET_PATH,
    PROCESSED_DIR,
    SPLIT_NAMES,
    SPLIT_ORDER,
    SPLIT_RATIOS,
    START_TIME_COLUMN,
    TEST_RATIO,
    TRAIN_RATIO,
    VALIDATION_RATIO,
)
from src.constants.paths import TEST_PATH, TRAIN_PATH, VALIDATION_PATH

logging.basicConfig(level=logging.INFO, format="%(message)s", stream=sys.stdout)
log = logging.getLogger(__name__)

# Rutas de salida por conjunto (sin magic strings en el resto del módulo).
SPLIT_PATHS: dict[str, Path] = {
    SPLIT_NAMES["train"]: TRAIN_PATH,
    SPLIT_NAMES["validation"]: VALIDATION_PATH,
    SPLIT_NAMES["test"]: TEST_PATH,
}

# Parquet: ZSTD, igual que en la limpieza.
PARQUET_COMPRESSION = "ZSTD"


# ---------------------------------------------------------------------------
# Tipos de resultado
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class SplitSpec:
    """Un conjunto del split: nombre, proporción, ruta y rango de filas."""

    name: str
    ratio: float
    path: Path
    start: int  # primera posición (0-based, inclusiva)
    end: int  # última posición (exclusiva)

    @property
    def count(self) -> int:
        return self.end - self.start


@dataclass
class SplitResult:
    """Resumen del split ejecutado."""

    total_rows: int
    splits: tuple[SplitSpec, ...]
    input_path: Path
    output_dir: Path


# ---------------------------------------------------------------------------
# Utilidades SQL / formateo
# ---------------------------------------------------------------------------


def q(col: str) -> str:
    """Entrecomilla un identificador de columna para SQL."""
    return '"' + col.replace('"', '""') + '"'


def fmt_int(n: int) -> str:
    return f"{n:,}".replace(",", " ")


def sql_path(path: Path) -> str:
    """Ruta para literales SQL (barras POSIX y comillas escapadas)."""
    return path.as_posix().replace("'", "''")


def log_progress(message: str) -> None:
    log.info("[split_data] %s", message)


def read_int(con: duckdb.DuckDBPyConnection, sql: str) -> int:
    row = con.execute(sql).fetchone()
    return int(row[0]) if row else 0


# ---------------------------------------------------------------------------
# Cálculo de cortes y escritura
# ---------------------------------------------------------------------------


def validate_ratios() -> None:
    """Comprueba que las proporciones sumen 1.0 (error en las constantes)."""
    total = sum(SPLIT_RATIOS.values())
    if abs(total - 1.0) > 1e-9:
        raise RuntimeError(
            f"Las proporciones del split suman {total}, no 1.0. "
            "Revisa SPLIT_RATIOS en src/constants/split.py."
        )


def compute_split_bounds(total_rows: int) -> tuple[SplitSpec, ...]:
    """Rangos de posiciones [start, end) para cada conjunto, en orden cronológico.

    train = (0, n_train), validation = (n_train, n_train+n_val),
    test = (resto). Sin solapes: se conserva el orden, nunca se baraja.
    """
    n_train = int(total_rows * TRAIN_RATIO)
    n_validation = int(total_rows * VALIDATION_RATIO)
    bounds = (
        SplitSpec("train", TRAIN_RATIO, SPLIT_PATHS[SPLIT_NAMES["train"]], 0, n_train),
        SplitSpec(
            "validation",
            VALIDATION_RATIO,
            SPLIT_PATHS[SPLIT_NAMES["validation"]],
            n_train,
            n_train + n_validation,
        ),
        SplitSpec(
            "test",
            TEST_RATIO,
            SPLIT_PATHS[SPLIT_NAMES["test"]],
            n_train + n_validation,
            total_rows,
        ),
    )
    if any(spec.count < 0 for spec in bounds):
        raise RuntimeError("Rangos de split inválidos (dataset demasiado pequeño).")
    return bounds


def check_input(
    con: duckdb.DuckDBPyConnection, source: str, input_path: Path
) -> int:
    """Valida la entrada y devuelve su número de registros."""
    if not input_path.exists():
        raise FileNotFoundError(
            f"No existe el dataset limpio: {input_path}. "
            "Ejecuta primero la limpieza (uv run clean-data)."
        )

    schema = con.execute(f"DESCRIBE SELECT * FROM {source}").fetchall()
    present = {str(row[0]) for row in schema}
    missing = [c for c in CLEAN_COLUMNS if c not in present]
    if missing:
        raise RuntimeError(
            "Al dataset limpio le faltan columnas esperadas: " + ", ".join(missing)
        )
    if START_TIME_COLUMN not in present:
        raise RuntimeError(
            f"El dataset limpio no tiene la columna de ordenación "
            f"{START_TIME_COLUMN!r}."
        )

    total = read_int(con, f"SELECT COUNT(*) FROM {source}")
    log_progress(
        f"Entrada: {fmt_int(total)} registros, {len(schema)} columnas"
    )
    return total


def write_split(
    con: duckdb.DuckDBPyConnection,
    source: str,
    spec: SplitSpec,
) -> None:
    """Escribe un conjunto: filas [start, end) del orden cronológico.

    Se materializa la ventana con ROW_NUMBER() sobre Start_Time ASC y se
    ordena igual al escribir, para que el Parquet salga ordenado. La
    escritura va a un temporal y se sustituye el destino al terminar.
    """
    spec.path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = spec.path.with_name(spec.path.stem + ".tmp.parquet")
    if tmp_path.exists():
        tmp_path.unlink()

    select_expr = ", ".join(q(col) for col in CLEAN_COLUMNS)
    sql = f"""
        COPY (
            SELECT {select_expr}
            FROM (
                SELECT {select_expr},
                       ROW_NUMBER() OVER (
                           ORDER BY {q(START_TIME_COLUMN)} ASC NULLS LAST
                       ) - 1 AS rn
                FROM {source}
            )
            WHERE rn >= {spec.start} AND rn < {spec.end}
            ORDER BY {q(START_TIME_COLUMN)} ASC NULLS LAST
        )
        TO '{sql_path(tmp_path)}' (FORMAT PARQUET, COMPRESSION {PARQUET_COMPRESSION})
    """
    con.execute(sql)
    tmp_path.replace(spec.path)
    log_progress(f"  {spec.name}: {fmt_int(spec.count)} registros -> {spec.path}")


def verify_splits(
    con: duckdb.DuckDBPyConnection, splits: tuple[SplitSpec, ...]
) -> None:
    """Relee cada Parquet: filas correctas, columnas y orden cronológico."""
    for spec in splits:
        src = f"read_parquet('{sql_path(spec.path)}')"
        rows = read_int(con, f"SELECT COUNT(*) FROM {src}")
        if rows != spec.count:
            raise RuntimeError(
                f"{spec.name}: {fmt_int(rows)} filas, se esperaban "
                f"{fmt_int(spec.count)}."
            )
        schema = con.execute(f"DESCRIBE SELECT * FROM {src}").fetchall()
        columns = [str(row[0]) for row in schema]
        if columns != CLEAN_COLUMNS:
            raise RuntimeError(
                f"{spec.name}: las columnas no coinciden con CLEAN_COLUMNS."
            )
        # Orden interno y global se comprueban con min/max por partición
        # (el orden de filas de un Parquet no es una garantía contractual).
        min_ts, max_ts = con.execute(
            f"SELECT MIN({q(START_TIME_COLUMN)}), MAX({q(START_TIME_COLUMN)}) "
            f"FROM {src}"
        ).fetchone()
        log_progress(
            f"  verificado {spec.name}: {fmt_int(rows)} filas, "
            f"Start_Time en [{min_ts}, {max_ts}]"
        )

    # Orden global entre particiones: máx(train) <= mín(validation)
    # <= máx(validation) <= mín(test). Las comparaciones de timestamps en
    # texto ISO (YYYY-MM-DD HH:MM:SS) ordenan igual que las fechas.
    ranges: list[tuple[str, str]] = []
    for spec in splits:
        src = f"read_parquet('{sql_path(spec.path)}')"
        lo, hi = con.execute(
            f"SELECT MIN({q(START_TIME_COLUMN)}), MAX({q(START_TIME_COLUMN)}) "
            f"FROM {src}"
        ).fetchone()
        ranges.append((str(lo), str(hi)))
    for idx in range(len(splits) - 1):
        hi_a = ranges[idx][1]
        lo_b = ranges[idx + 1][0]
        if hi_a > lo_b:
            raise RuntimeError(
                f"Solape cronológico entre {splits[idx].name} y "
                f"{splits[idx + 1].name}: máx={hi_a} > mín={lo_b}."
            )
    log_progress("Orden cronológico global (train ≤ validation ≤ test): OK")


# ---------------------------------------------------------------------------
# Punto de entrada
# ---------------------------------------------------------------------------


def run_split(
    input_path: Path = CLEAN_DATASET_PATH,
    output_dir: Path = PROCESSED_DIR,
) -> SplitResult:
    """Ejecuta el split cronológico completo y devuelve un resumen."""
    validate_ratios()
    source = f"read_parquet('{sql_path(input_path)}')"

    log_progress(f"Dataset limpio: {input_path}")
    log_progress(f"Carpeta de salida: {output_dir}")

    con = duckdb.connect()
    try:
        total_rows = check_input(con, source, input_path)
        if total_rows == 0:
            raise RuntimeError("El dataset limpio está vacío.")

        splits = compute_split_bounds(total_rows)
        log_progress(
            "Cortes cronológicos (sin barajar): "
            + ", ".join(
                f"{s.name}={fmt_int(s.count)} ({s.ratio:.0%})" for s in splits
            )
        )

        for spec in splits:
            write_split(con, source, spec)

        verify_splits(con, splits)
    except duckdb.Error as exc:
        raise RuntimeError(f"Error de lectura/escritura DuckDB: {exc}") from exc
    finally:
        con.close()

    return SplitResult(
        total_rows=total_rows,
        splits=splits,
        input_path=input_path,
        output_dir=output_dir,
    )


def main() -> int:
    try:
        result = run_split()
    except (FileNotFoundError, RuntimeError) as exc:
        log.error("ERROR: %s", exc)
        return 1

    total = result.total_rows
    log_progress("Resumen del split:")
    for spec in SPLIT_ORDER:
        s = next(x for x in result.splits if x.name == spec)
        pct = (s.count / total * 100.0) if total else 0.0
        log_progress(
            f"  {s.name:<11} {fmt_int(s.count):>10} registros ({pct:.2f}%) -> {s.path}"
        )
    log_progress(f"  Total:      {fmt_int(total)} registros")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
