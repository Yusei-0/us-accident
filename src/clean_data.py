"""Primera limpieza del dataset US Accidents.

Lee todos los Parquet de data/raw/data/*.parquet con DuckDB y escribe un
único archivo limpio en data/interim/us_accidents_clean.parquet:

- Elimina las columnas indicadas en COLUMNS_TO_DROP.
- Revisa registros duplicados y elimina las filas idénticas en las
  columnas conservadas (SELECT DISTINCT), informando de los conteos
  antes y después. Los nulos, los valores fuera de rango y el resto de
  valores NO se modifican en esta etapa.

Uso (desde la raíz del proyecto):

    uv run clean-data
    # equivale a:
    uv run python src/clean_data.py
"""

from __future__ import annotations

import logging
import sys
from dataclasses import dataclass
from pathlib import Path

import duckdb

# ---------------------------------------------------------------------------
# Rutas y constantes
# ---------------------------------------------------------------------------

ROOT_DIR = Path(__file__).resolve().parents[1]
DATA_GLOB = ROOT_DIR / "data" / "raw" / "data" / "*.parquet"
OUTPUT_PATH = ROOT_DIR / "data" / "interim" / "us_accidents_clean.parquet"

# Columnas a eliminar (nombres exactos del dataset).
COLUMNS_TO_DROP: list[str] = [
    "ID",
    "Source",
    "End_Time",
    "End_Lat",
    "End_Lng",
    "Description",
    "Street",
    "City",
    "County",
    "State",
    "Zipcode",
    "Country",
    "Timezone",
    "Airport_Code",
    "Weather_Timestamp",
    "Wind_Chill(F)",
    "Turning_Loop",
]

# Columnas que se conservan, en este orden (29 columnas).
KEEP_COLUMNS: list[str] = [
    "Severity",
    "Start_Time",
    "Start_Lat",
    "Start_Lng",
    "Distance(mi)",
    "Temperature(F)",
    "Humidity(%)",
    "Pressure(in)",
    "Visibility(mi)",
    "Wind_Direction",
    "Wind_Speed(mph)",
    "Precipitation(in)",
    "Weather_Condition",
    "Amenity",
    "Bump",
    "Crossing",
    "Give_Way",
    "Junction",
    "No_Exit",
    "Railway",
    "Roundabout",
    "Station",
    "Stop",
    "Traffic_Calming",
    "Traffic_Signal",
    "Sunrise_Sunset",
    "Civil_Twilight",
    "Nautical_Twilight",
    "Astronomical_Twilight",
]

ID_COLUMN = "ID"  # se usa para el conteo de duplicados antes de eliminarla

logging.basicConfig(level=logging.INFO, format="%(message)s", stream=sys.stdout)
log = logging.getLogger(__name__)


@dataclass
class DuplicateStats:
    """Resultado de la revisión de duplicados sobre los datos de entrada."""

    total_rows: int
    null_id_rows: int | None
    duplicate_id_rows: int | None
    duplicate_rows_kept_cols: int


@dataclass
class CleanResult:
    """Resumen de la limpieza ejecutada."""

    input_files: int
    rows_in: int
    columns_in: int
    duplicates: DuplicateStats
    rows_out: int
    output_path: Path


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
    log.info("[clean_data] %s", message)


def read_one(con: duckdb.DuckDBPyConnection, sql: str) -> int:
    row = con.execute(sql).fetchone()
    return int(row[0]) if row else 0


# ---------------------------------------------------------------------------
# Lectura y comprobaciones
# ---------------------------------------------------------------------------


def discover_files(data_glob: Path) -> list[Path]:
    files = sorted(data_glob.parent.glob(data_glob.name))
    if not files:
        raise FileNotFoundError(
            f"No se encontraron archivos Parquet en {data_glob}. "
            "Descarga primero el dataset (uv run download-dataset)."
        )
    log_progress(f"Archivos Parquet encontrados: {len(files)}")
    return files


def get_schema(
    con: duckdb.DuckDBPyConnection, source: str
) -> list[tuple[str, str]]:
    desc = con.execute(f"DESCRIBE SELECT * FROM {source}").fetchall()
    return [(str(r[0]), str(r[1])) for r in desc]


def validate_expected_columns(schema: list[tuple[str, str]]) -> None:
    """Comprueba que existan las columnas a conservar y a eliminar."""
    present = {name for name, _ in schema}
    expected = set(KEEP_COLUMNS) | set(COLUMNS_TO_DROP)
    missing = sorted(expected - present)
    if missing:
        raise RuntimeError(
            "Faltan columnas esperadas en el dataset: " + ", ".join(missing)
        )
    extra = sorted(present - expected)
    if extra:
        log_progress(
            "Columnas no clasificadas (se ignoran, no entran en la salida): "
            + ", ".join(extra)
        )


def check_duplicates(
    con: duckdb.DuckDBPyConnection,
    source: str,
    schema: list[tuple[str, str]],
    total_rows: int,
) -> DuplicateStats:
    """IDs repetidos y filas idénticas en las columnas conservadas."""
    log_progress("Revisando duplicados en los datos de entrada...")

    null_id_rows: int | None = None
    duplicate_id_rows: int | None = None
    if ID_COLUMN in {name for name, _ in schema}:
        null_id_rows = read_one(
            con, f'SELECT COUNT(*) FROM {source} WHERE {q(ID_COLUMN)} IS NULL'
        )
        distinct_ids = read_one(
            con, f"SELECT COUNT(DISTINCT {q(ID_COLUMN)}) FROM {source}"
        )
        duplicate_id_rows = total_rows - null_id_rows - distinct_ids

    log_progress(
        "Contando filas idénticas en las columnas conservadas "
        "(SELECT DISTINCT, puede tardar)..."
    )
    keep_expr = ", ".join(q(col) for col in KEEP_COLUMNS)
    distinct_rows = read_one(
        con, f"SELECT COUNT(*) FROM (SELECT DISTINCT {keep_expr} FROM {source})"
    )
    duplicate_rows = total_rows - distinct_rows

    log_progress(f"IDs repetidos: {_fmt_optional(duplicate_id_rows)}")
    log_progress(
        f"Filas duplicadas en columnas conservadas: {fmt_int(duplicate_rows)}"
    )
    return DuplicateStats(
        total_rows=total_rows,
        null_id_rows=null_id_rows,
        duplicate_id_rows=duplicate_id_rows,
        duplicate_rows_kept_cols=duplicate_rows,
    )


def _fmt_optional(value: int | None) -> str:
    return fmt_int(value) if value is not None else "n/a (sin columna ID)"


# ---------------------------------------------------------------------------
# Escritura del dataset limpio
# ---------------------------------------------------------------------------


def write_clean_parquet(
    con: duckdb.DuckDBPyConnection, source: str, output_path: Path
) -> None:
    """Escribe las columnas conservadas, deduplicadas, en un solo Parquet.

    Se escribe primero a un archivo temporal y luego se sustituye el
    destino, para no dejar un archivo limpio a medias si algo falla.
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = output_path.with_name(output_path.stem + ".tmp.parquet")
    if tmp_path.exists():
        tmp_path.unlink()

    keep_expr = ", ".join(q(col) for col in KEEP_COLUMNS)
    sql = (
        f"COPY (SELECT DISTINCT {keep_expr} FROM {source}) "
        f"TO '{sql_path(tmp_path)}' (FORMAT PARQUET, COMPRESSION ZSTD)"
    )
    con.execute(sql)
    tmp_path.replace(output_path)
    log_progress(f"Archivo limpio escrito: {output_path}")


def verify_output(
    con: duckdb.DuckDBPyConnection,
    output_path: Path,
    expected_rows: int,
) -> tuple[int, list[str]]:
    """Relee el Parquet generado: filas y columnas resultantes."""
    source = f"read_parquet('{sql_path(output_path)}')"
    rows_out = read_one(con, f"SELECT COUNT(*) FROM {source}")
    schema = get_schema(con, source)
    columns = [name for name, _ in schema]

    leaked = [c for c in COLUMNS_TO_DROP if c in columns]
    if leaked:
        raise RuntimeError(
            "La salida contiene columnas que debían eliminarse: "
            + ", ".join(leaked)
        )
    if columns != KEEP_COLUMNS:
        raise RuntimeError(
            "Las columnas de salida no coinciden con las conservadas esperadas."
        )
    if rows_out != expected_rows:
        raise RuntimeError(
            f"Registros de salida ({rows_out}) != esperados ({expected_rows})."
        )
    return rows_out, columns


# ---------------------------------------------------------------------------
# Punto de entrada
# ---------------------------------------------------------------------------


def run_cleaning(
    data_glob: Path = DATA_GLOB, output_path: Path = OUTPUT_PATH
) -> CleanResult:
    """Ejecuta la limpieza completa y devuelve un resumen."""
    log_progress(f"Dataset de entrada: {data_glob}")
    log_progress(f"Archivo de salida:  {output_path}")
    files = discover_files(data_glob)
    source = f"read_parquet('{sql_path(data_glob)}')"

    con = duckdb.connect()
    try:
        schema = get_schema(con, source)
        validate_expected_columns(schema)
        total_rows = read_one(con, f"SELECT COUNT(*) FROM {source}")
        log_progress(
            f"Entrada: {fmt_int(total_rows)} registros, "
            f"{len(schema)} columnas -> se conservan {len(KEEP_COLUMNS)}, "
            f"se eliminan {len(COLUMNS_TO_DROP)}"
        )

        duplicates = check_duplicates(con, source, schema, total_rows)
        expected_rows = total_rows - duplicates.duplicate_rows_kept_cols

        write_clean_parquet(con, source, output_path)
        rows_out, _ = verify_output(con, output_path, expected_rows)
    except duckdb.Error as exc:
        raise RuntimeError(f"Error de lectura/escritura DuckDB: {exc}") from exc
    finally:
        con.close()

    return CleanResult(
        input_files=len(files),
        rows_in=total_rows,
        columns_in=len(schema),
        duplicates=duplicates,
        rows_out=rows_out,
        output_path=output_path,
    )


def main() -> int:
    try:
        result = run_cleaning()
    except (FileNotFoundError, RuntimeError) as exc:
        log.error("ERROR: %s", exc)
        return 1

    log_progress("Resumen de la limpieza:")
    log_progress(f"  Archivos de entrada:      {result.input_files}")
    log_progress(f"  Registros de entrada:     {fmt_int(result.rows_in)}")
    log_progress(f"  Columnas de entrada:      {result.columns_in}")
    log_progress(
        "  IDs duplicados (entrada): "
        f"{_fmt_optional(result.duplicates.duplicate_id_rows)}"
    )
    log_progress(
        "  Duplicados eliminados:      "
        f"{fmt_int(result.duplicates.duplicate_rows_kept_cols)}"
    )
    log_progress(f"  Registros de salida:      {fmt_int(result.rows_out)}")
    log_progress(f"  Columnas de salida:       {len(KEEP_COLUMNS)}")
    log_progress(f"  Archivo generado:         {result.output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
