"""Validación de calidad e integridad del dataset US Accidents.

Script SOLO de inspección: no modifica el dataset, no elimina registros,
no imputa nulos, no transforma ni codifica variables, no realiza splits
train/test y no entrena modelos. Genera un informe Markdown con los
problemas encontrados y sus estadísticas.

Uso (desde la raíz del proyecto):

    uv run python src/validate_data.py

Salida: reports/data_validation.md
"""

from __future__ import annotations

import logging
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import duckdb

# ---------------------------------------------------------------------------
# Rutas y constantes
# ---------------------------------------------------------------------------

ROOT_DIR = Path(__file__).resolve().parents[1]
DATA_GLOB = ROOT_DIR / "data" / "raw" / "data" / "*.parquet"
REPORT_PATH = ROOT_DIR / "reports" / "data_validation.md"
TOP_CATEGORIES = 10  # categorías más frecuentes por variable categórica

# Columnas que deben existir en el dataset (esquema esperado).
EXPECTED_COLUMNS: list[str] = [
    "ID",
    "Source",
    "Severity",
    "Start_Time",
    "End_Time",
    "Start_Lat",
    "Start_Lng",
    "End_Lat",
    "End_Lng",
    "Distance(mi)",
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
    "Temperature(F)",
    "Wind_Chill(F)",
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
    "Turning_Loop",
    "Sunrise_Sunset",
    "Civil_Twilight",
    "Nautical_Twilight",
    "Astronomical_Twilight",
]

TARGET_COLUMN = "Severity"
VALID_SEVERITY_VALUES: set[int] = {1, 2, 3, 4}
ID_COLUMN = "ID"

# Columnas numéricas a resumir. Los rangos razonables se usan SOLO para marcar
# valores sospechosos en el informe: nunca se eliminan ni se corrigen.
NUMERIC_COLUMNS: list[str] = [
    "Temperature(F)",
    "Wind_Chill(F)",
    "Humidity(%)",
    "Pressure(in)",
    "Visibility(mi)",
    "Wind_Speed(mph)",
    "Precipitation(in)",
    "Distance(mi)",
    "Start_Lat",
    "Start_Lng",
    "End_Lat",
    "End_Lng",
]

# Rangos razonables (checks de cordura). `None` = sin cota en ese extremo.
REASONABLE_RANGES: dict[str, tuple[float | None, float | None]] = {
    "Temperature(F)": (-80.0, 140.0),
    "Wind_Chill(F)": (-120.0, 100.0),
    "Humidity(%)": (0.0, 100.0),
    "Pressure(in)": (25.0, 35.0),
    "Visibility(mi)": (0.0, 100.0),
    "Wind_Speed(mph)": (0.0, 250.0),
    "Precipitation(in)": (0.0, 50.0),
    "Distance(mi)": (0.0, None),
    "Start_Lat": (-90.0, 90.0),
    "Start_Lng": (-180.0, 180.0),
    "End_Lat": (-90.0, 90.0),
    "End_Lng": (-180.0, 180.0),
}

COORD_COLUMNS: dict[str, tuple[float, float]] = {
    "Start_Lat": (-90.0, 90.0),
    "End_Lat": (-90.0, 90.0),
    "Start_Lng": (-180.0, 180.0),
    "End_Lng": (-180.0, 180.0),
}

START_TIME_COLUMN = "Start_Time"
END_TIME_COLUMN = "End_Time"

CATEGORICAL_COLUMNS: list[str] = [
    "City",
    "Street",
    "State",
    "Source",
    "Weather_Condition",
    "Wind_Direction",
    "Airport_Code",
    "Zipcode",
]

# Umbral orientativo para marcar una columna categórica como "alta cardinalidad".
HIGH_CARDINALITY_THRESHOLD = 1000

# Umbral orientativo para marcar una columna con nulos como "elevada proporción".
HIGH_NULL_RATIO_THRESHOLD_PCT = 50.0

logging.basicConfig(level=logging.INFO, format="%(message)s", stream=sys.stdout)
log = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Tipos de resultado
# ---------------------------------------------------------------------------


@dataclass
class Issue:
    """Un problema encontrado: variable, magnitud y acción propuesta."""

    variable: str
    description: str
    affected_records: int | None
    affected_pct: float | None
    suggested_action: str


@dataclass
class ValidationReport:
    """Contenedor de todos los resultados de la validación."""

    total_rows: int = 0
    num_columns: int = 0
    files: list[str] = field(default_factory=list)
    file_row_counts: dict[str, int] = field(default_factory=dict)
    schema_by_file: dict[str, list[tuple[str, str]]] = field(default_factory=dict)
    schemas_match: bool = False
    expected_columns_present: bool = False
    missing_columns: list[str] = field(default_factory=list)
    extra_columns: list[str] = field(default_factory=list)
    columns: list[tuple[str, str]] = field(default_factory=list)  # (nombre, tipo)

    # B. Target
    severity_distribution: list[tuple[Any, int, float]] = field(default_factory=list)
    severity_nulls: int = 0
    severity_invalid_count: int = 0
    severity_invalid_values: list[Any] = field(default_factory=list)

    # C. Duplicados
    duplicate_id_records: int = 0
    distinct_ids: int = 0
    null_id_records: int = 0
    duplicate_full_rows: int = 0

    # D. Nulos (ordenado de mayor a menor %)
    null_stats: list[tuple[str, int, float]] = field(default_factory=list)

    # E. Numéricas: col -> {min, mean, median, std, q25, q75, q95, max, outliers}
    numeric_stats: dict[str, dict[str, Any]] = field(default_factory=dict)

    # F. Temporal
    temporal: dict[str, Any] = field(default_factory=dict)

    # G. Categóricas: col -> {unique, top: [(valor, n, pct)]}
    categorical_stats: dict[str, dict[str, Any]] = field(default_factory=dict)

    # H. Constantes
    constant_columns: list[tuple[str, Any]] = field(default_factory=list)

    # I. Geográficas: col -> {nulls, invalid, total_valid}
    geo_stats: dict[str, dict[str, int]] = field(default_factory=dict)

    issues: list[Issue] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Utilidades SQL / formateo
# ---------------------------------------------------------------------------


def q(col: str) -> str:
    """Entrecomilla un identificador de columna para SQL."""
    return '"' + col.replace('"', '""') + '"'


def pct(part: float, total: float) -> float:
    return (part / total * 100.0) if total else 0.0


def fmt_int(n: int) -> str:
    return f"{n:,}".replace(",", " ")


def fmt_num(value: Any, decimals: int = 2) -> str:
    if value is None:
        return "—"
    return f"{float(value):,.{decimals}f}".replace(",", " ")


def fmt_pct(value: float) -> str:
    return f"{value:.2f}%"


def esc(cell: Any) -> str:
    """Escapa una celda para tablas Markdown."""
    text = "—" if cell is None else str(cell)
    return text.replace("|", "\\|").replace("\n", " ")


def table(headers: list[str], rows: list[list[Any]]) -> str:
    """Construye una tabla Markdown a partir de cabeceras y filas."""
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
    ]
    for row in rows:
        lines.append("| " + " | ".join(esc(c) for c in row) + " |")
    return "\n".join(lines)


def log_progress(message: str) -> None:
    log.info("[validate_data] %s", message)


def read_one(
    con: duckdb.DuckDBPyConnection, sql: str, params: list[Any] | None = None
) -> Any:
    """Ejecuta una consulta y devuelve la primera columna de la primera fila."""
    row = con.execute(sql, params or []).fetchone()
    return row[0] if row else None


# ---------------------------------------------------------------------------
# A. Integridad general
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


def check_file_schemas(
    con: duckdb.DuckDBPyConnection, files: list[Path]
) -> dict[str, list[tuple[str, str]]]:
    """Esquema (columna, tipo) de cada archivo, para compararlos entre sí."""
    schemas: dict[str, list[tuple[str, str]]] = {}
    for path in files:
        try:
            desc = con.execute(
                f"DESCRIBE SELECT * FROM read_parquet('{path.as_posix()}')"
            ).fetchall()
        except duckdb.Error as exc:
            raise RuntimeError(f"Error leyendo el esquema de {path.name}: {exc}") from exc
        schemas[path.name] = [(str(r[0]), str(r[1])) for r in desc]
    schemas_match = len({tuple(s) for s in schemas.values()}) <= 1
    log_progress(
        f"Esquemas por archivo: {'idénticos' if schemas_match else 'DIFERENTES'} "
        f"({len(schemas)} archivo(s))"
    )
    return schemas


def get_global_schema(
    con: duckdb.DuckDBPyConnection, source: str
) -> list[tuple[str, str]]:
    desc = con.execute(f"DESCRIBE SELECT * FROM {source}").fetchall()
    return [(str(r[0]), str(r[1])) for r in desc]


def check_general_integrity(
    con: duckdb.DuckDBPyConnection, source: str, files: list[Path], report: ValidationReport
) -> None:
    """A. Total de registros/columnas, esquemas por archivo y columnas esperadas."""
    log_progress("A. Comprobando integridad general...")

    report.files = [f.name for f in files]
    report.schema_by_file = check_file_schemas(con, files)
    report.schemas_match = len({tuple(s) for s in report.schema_by_file.values()}) <= 1

    report.columns = get_global_schema(con, source)
    report.num_columns = len(report.columns)

    present = {name for name, _ in report.columns}
    report.missing_columns = [c for c in EXPECTED_COLUMNS if c not in present]
    report.extra_columns = [name for name, _ in report.columns if name not in EXPECTED_COLUMNS]
    report.expected_columns_present = not report.missing_columns

    report.total_rows = int(read_one(con, f"SELECT COUNT(*) FROM {source}"))
    for path in files:
        report.file_row_counts[path.name] = int(
            read_one(con, f"SELECT COUNT(*) FROM read_parquet('{path.as_posix()}')")
        )
    log_progress(
        f"Registros totales: {fmt_int(report.total_rows)} | columnas: {report.num_columns}"
    )


# ---------------------------------------------------------------------------
# B. Target: Severity
# ---------------------------------------------------------------------------


def validate_target(
    con: duckdb.DuckDBPyConnection, source: str, report: ValidationReport
) -> None:
    """B. Nulos, valores fuera de {1,2,3,4} y distribución del target."""
    log_progress("B. Validando el target (Severity)...")
    total = report.total_rows

    report.severity_nulls = int(
        read_one(
            con,
            f"SELECT COUNT(*) FROM {source} WHERE {q(TARGET_COLUMN)} IS NULL",
        )
    )

    # Distribución absoluta y porcentual (incluye la clase nula si existe).
    rows = con.execute(
        f"""
        SELECT {q(TARGET_COLUMN)} AS value, COUNT(*) AS n
        FROM {source}
        GROUP BY {q(TARGET_COLUMN)}
        ORDER BY {q(TARGET_COLUMN)} NULLS LAST
        """
    ).fetchall()
    report.severity_distribution = [
        (value, int(n), pct(int(n), total)) for value, n in rows
    ]

    invalid_rows = [
        (value, int(n))
        for value, n, _ in report.severity_distribution
        if value is not None and int(value) not in VALID_SEVERITY_VALUES
    ]
    report.severity_invalid_values = [v for v, _ in invalid_rows]
    report.severity_invalid_count = sum(n for _, n in invalid_rows)
    log_progress(
        f"Severity: nulos={fmt_int(report.severity_nulls)}, "
        f"fuera de {{1,2,3,4}}={fmt_int(report.severity_invalid_count)}"
    )


# ---------------------------------------------------------------------------
# C. Duplicados
# ---------------------------------------------------------------------------


def validate_duplicates(
    con: duckdb.DuckDBPyConnection,
    source: str,
    columns: list[tuple[str, str]],
    report: ValidationReport,
) -> None:
    """C. IDs duplicados y filas completamente duplicadas (sin eliminar nada)."""
    log_progress("C. Comprobando duplicados...")

    report.null_id_records = int(
        read_one(con, f"SELECT COUNT(*) FROM {source} WHERE {q(ID_COLUMN)} IS NULL")
    )
    report.distinct_ids = int(
        read_one(con, f"SELECT COUNT(DISTINCT {q(ID_COLUMN)}) FROM {source}")
    )
    # Registros sobrantes por IDs repetidos (total - IDs distintos, sin contar nulos).
    report.duplicate_id_records = (
        report.total_rows - report.null_id_records - report.distinct_ids
    )

    log_progress("C.2 Contando filas completamente duplicadas (puede tardar)...")
    all_cols = ", ".join(q(name) for name, _ in columns)
    distinct_rows = int(
        read_one(con, f"SELECT COUNT(*) FROM (SELECT DISTINCT {all_cols} FROM {source})")
    )
    report.duplicate_full_rows = report.total_rows - distinct_rows
    log_progress(
        f"Duplicados: IDs repetidos={fmt_int(report.duplicate_id_records)}, "
        f"filas idénticas={fmt_int(report.duplicate_full_rows)}"
    )


# ---------------------------------------------------------------------------
# D. Valores nulos
# ---------------------------------------------------------------------------


def validate_nulls(
    con: duckdb.DuckDBPyConnection,
    source: str,
    columns: list[tuple[str, str]],
    report: ValidationReport,
) -> None:
    """D. Cantidad y % de nulos por columna, ordenado de mayor a menor."""
    log_progress("D. Calculando valores nulos por columna...")
    total = report.total_rows

    null_exprs = ", ".join(
        f"COUNT(*) FILTER (WHERE {q(name)} IS NULL) AS {q(name)}" for name, _ in columns
    )
    row = con.execute(f"SELECT {null_exprs} FROM {source}").fetchone()
    counts = {name: int(row[i]) for i, (name, _) in enumerate(columns)}

    report.null_stats = sorted(
        ((name, counts[name], pct(counts[name], total)) for name, _ in columns),
        key=lambda t: t[2],
        reverse=True,
    )
    log_progress(
        f"D. Columnas sin nulos: "
        f"{sum(1 for _, n, _ in report.null_stats if n == 0)}"
    )


# ---------------------------------------------------------------------------
# E. Valores numéricos
# ---------------------------------------------------------------------------


def validate_numeric(
    con: duckdb.DuckDBPyConnection, source: str, report: ValidationReport
) -> None:
    """E. Estadísticas descriptivas y valores fuera de rango razonable."""
    log_progress("E. Calculando estadísticas numéricas...")
    total = report.total_rows

    for col in NUMERIC_COLUMNS:
        qc = q(col)
        row = con.execute(
            f"""
            SELECT
                MIN({qc}),
                AVG({qc}),
                approx_quantile({qc}, 0.50),
                STDDEV_SAMP({qc}),
                approx_quantile({qc}, 0.25),
                approx_quantile({qc}, 0.75),
                approx_quantile({qc}, 0.95),
                MAX({qc}),
                COUNT({qc})
            FROM {source}
            """
        ).fetchone()
        keys = ["min", "mean", "median", "std", "q25", "q75", "q95", "max", "count"]
        stats: dict[str, Any] = dict(zip(keys, row))

        low, high = REASONABLE_RANGES.get(col, (None, None))
        conditions: list[str] = []
        if low is not None:
            conditions.append(f"{qc} < {low}")
        if high is not None:
            conditions.append(f"{qc} > {high}")
        outliers = 0
        if conditions:
            outliers = int(
                read_one(
                    con,
                    f"SELECT COUNT(*) FROM {source} "
                    f"WHERE {' OR '.join(conditions)}",
                )
            )
        stats["out_of_range"] = outliers
        stats["out_of_range_pct"] = pct(outliers, total)
        report.numeric_stats[col] = stats
    log_progress("E. Estadísticas numéricas calculadas.")


# ---------------------------------------------------------------------------
# F. Fechas y consistencia temporal
# ---------------------------------------------------------------------------


def validate_temporal(
    con: duckdb.DuckDBPyConnection, source: str, report: ValidationReport
) -> None:
    """F. Parseo de fechas_str, nulos, orden Start<=End y rango temporal."""
    log_progress("F. Validando consistencia temporal...")
    total = report.total_rows

    query = f"""
        WITH parsed AS (
            SELECT
                TRY_CAST({q(START_TIME_COLUMN)} AS TIMESTAMP) AS start_ts,
                TRY_CAST({q(END_TIME_COLUMN)} AS TIMESTAMP) AS end_ts,
                {q(START_TIME_COLUMN)} AS start_raw,
                {q(END_TIME_COLUMN)} AS end_raw
            FROM {source}
        )
        SELECT
            COUNT(*) AS total_rows,
            COUNT(start_ts) AS valid_start,
            COUNT(end_ts) AS valid_end,
            COUNT(*) FILTER (WHERE start_raw IS NULL) AS null_start,
            COUNT(*) FILTER (WHERE end_raw IS NULL) AS null_end,
            COUNT(*) FILTER (WHERE start_raw IS NOT NULL AND start_ts IS NULL) AS invalid_start,
            COUNT(*) FILTER (WHERE end_raw IS NOT NULL AND end_ts IS NULL) AS invalid_end,
            COUNT(*) FILTER (
                WHERE start_ts IS NOT NULL AND end_ts IS NOT NULL AND end_ts < start_ts
            ) AS end_before_start,
            MIN(start_ts) AS min_start,
            MAX(start_ts) AS max_start,
            MIN(end_ts) AS min_end,
            MAX(end_ts) AS max_end
        FROM parsed
    """
    row = con.execute(query).fetchone()
    keys = [
        "total_rows", "valid_start", "valid_end", "null_start", "null_end",
        "invalid_start", "invalid_end", "end_before_start",
        "min_start", "max_start", "min_end", "max_end",
    ]
    report.temporal = dict(zip(keys, row))
    invalid = int(report.temporal["end_before_start"])
    log_progress(
        f"F. End_Time < Start_Time: {fmt_int(invalid)} registros "
        f"({fmt_pct(pct(invalid, total))})"
    )


# ---------------------------------------------------------------------------
# G. Variables categóricas
# ---------------------------------------------------------------------------


def validate_categorical(
    con: duckdb.DuckDBPyConnection, source: str, report: ValidationReport
) -> None:
    """G. Cardinalidad y categorías más frecuentes (sin encoding)."""
    log_progress("G. Analizando variables categóricas...")
    total = report.total_rows

    for col in CATEGORICAL_COLUMNS:
        qc = q(col)
        unique_count = int(
            read_one(con, f"SELECT COUNT(DISTINCT {qc}) FROM {source}")
        )
        top_rows = con.execute(
            f"""
            SELECT {qc} AS value, COUNT(*) AS n
            FROM {source}
            GROUP BY {qc}
            ORDER BY n DESC, {qc} NULLS LAST
            LIMIT ?
            """,
            [TOP_CATEGORIES],
        ).fetchall()
        top = [(v, int(n), pct(int(n), total)) for v, n in top_rows]
        report.categorical_stats[col] = {"unique": unique_count, "top": top}
    log_progress("G. Cardinalidad categórica calculada.")


# ---------------------------------------------------------------------------
# H. Variables constantes
# ---------------------------------------------------------------------------


def validate_constant_columns(
    con: duckdb.DuckDBPyConnection,
    source: str,
    columns: list[tuple[str, str]],
    report: ValidationReport,
) -> None:
    """H. Columnas con un único valor distinto (sin variabilidad)."""
    log_progress("H. Buscando variables constantes...")
    for name, _ in columns:
        distinct_count = int(
            read_one(con, f"SELECT COUNT(DISTINCT {q(name)}) FROM {source}")
        )
        if distinct_count == 1:
            value = read_one(
                con, f"SELECT MIN({q(name)}) FROM {source}"
            )
            report.constant_columns.append((name, value))
    log_progress(f"H. Columnas constantes: {len(report.constant_columns)}")


# ---------------------------------------------------------------------------
# I. Coordenadas geográficas
# ---------------------------------------------------------------------------


def validate_geography(
    con: duckdb.DuckDBPyConnection, source: str, report: ValidationReport
) -> None:
    """I. Rangos de latitud/longitud, nulos e inválidos por coordenada."""
    log_progress("I. Validando coordenadas geográficas...")
    total = report.total_rows

    for col, (low, high) in COORD_COLUMNS.items():
        qc = q(col)
        nulls = int(read_one(con, f"SELECT COUNT(*) FROM {source} WHERE {qc} IS NULL"))
        invalid = int(
            read_one(
                con,
                f"SELECT COUNT(*) FROM {source} WHERE {qc} < {low} OR {qc} > {high}",
            )
        )
        valid = total - nulls - invalid
        report.geo_stats[col] = {
            "nulls": nulls,
            "invalid": invalid,
            "valid": valid,
        }
    log_progress("I. Validación geográfica completada.")


# ---------------------------------------------------------------------------
# Problemas encontrados (sección 11 del informe)
# ---------------------------------------------------------------------------


def build_issues(report: ValidationReport) -> list[Issue]:
    """Consolida los hallazgos con variable, magnitud y acción propuesta."""
    total = report.total_rows
    issues: list[Issue] = []

    def add(
        variable: str,
        description: str,
        records: int | None,
        action: str,
    ) -> None:
        issues.append(
            Issue(
                variable=variable,
                description=description,
                affected_records=records,
                affected_pct=pct(records, total) if records is not None else None,
                suggested_action=action,
            )
        )

    # A. Integridad / esquema
    if not report.schemas_match:
        add(
            "— (archivos Parquet)",
            "Los archivos Parquet no tienen todos el mismo esquema.",
            None,
            "Revisar los archivos divergentes y decidir si se unifican o se excluyen.",
        )
    for col in report.missing_columns:
        add(
            col,
            "Columna esperada ausente en el dataset.",
            None,
            "Confirmar si la columna debe recuperarse de la fuente o descartarse del análisis.",
        )

    # B. Target
    if report.severity_nulls > 0:
        add(
            TARGET_COLUMN,
            "Valores nulos en la variable objetivo.",
            report.severity_nulls,
            "Decidir en limpieza: eliminar esos registros o imputar la clase (p. ej. la mayoritaria).",
        )
    if report.severity_invalid_count > 0:
        vals = ", ".join(str(v) for v in report.severity_invalid_values)
        add(
            TARGET_COLUMN,
            f"Valores fuera del dominio esperado {{1, 2, 3, 4}}: {vals}.",
            report.severity_invalid_count,
            "Revisar con la fuente; excluir o recodificar según se confirme el error.",
        )

    # C. Duplicados
    if report.null_id_records > 0:
        add(
            ID_COLUMN,
            "IDs nulos (no se puede garantizar unicidad).",
            report.null_id_records,
            "Revisar la fuente; valorar excluir estos registros en limpieza.",
        )
    if report.duplicate_id_records > 0:
        add(
            ID_COLUMN,
            "Registros con ID repetido (mismo identificador en más de una fila).",
            report.duplicate_id_records,
            "Decidir criterio de deduplicación (p. ej. conservar el primero) en limpieza.",
        )
    if report.duplicate_full_rows > 0:
        add(
            "— (registro completo)",
            "Filas completamente duplicadas en todas las columnas.",
            report.duplicate_full_rows,
            "Eliminar duplicados exactos en la etapa de limpieza.",
        )

    # D. Nulos por columna
    for name, count, percentage in report.null_stats:
        if count > 0:
            level = (
                "elevada"
                if percentage >= HIGH_NULL_RATIO_THRESHOLD_PCT
                else "detectada"
            )
            add(
                name,
                f"Valores nulos ({level} proporción): {fmt_int(count)} registros.",
                count,
                "Valorar imputación, creación de indicador de ausencia o descarte de la variable.",
            )

    # E. Numéricas fuera de rango razonable
    for col, stats in report.numeric_stats.items():
        if stats["out_of_range"] > 0:
            low, high = REASONABLE_RANGES.get(col, (None, None))
            add(
                col,
                f"Valores fuera del rango razonable [{low}, {high}].",
                int(stats["out_of_range"]),
                "Inspeccionar casos extremos; decidir winsorización, corrección o exclusión en limpieza.",
            )

    # F. Temporal
    t = report.temporal
    if t:
        if int(t["invalid_start"]) > 0:
            add(
                START_TIME_COLUMN,
                "Fechas de inicio no interpretables como fecha (TRY_CAST → NULL).",
                int(t["invalid_start"]),
                "Revisar el formato en la fuente; corregir el parseo o excluir registros.",
            )
        if int(t["invalid_end"]) > 0:
            add(
                END_TIME_COLUMN,
                "Fechas de fin no interpretables como fecha (TRY_CAST → NULL).",
                int(t["invalid_end"]),
                "Revisar el formato en la fuente; corregir el parseo o excluir registros.",
            )
        if int(t["end_before_start"]) > 0:
            add(
                f"{START_TIME_COLUMN} / {END_TIME_COLUMN}",
                "End_Time anterior a Start_Time (duración negativa).",
                int(t["end_before_start"]),
                "Revisar la causa (error de captura o zona horaria); corregir o excluir en limpieza.",
            )

    # G. Alta cardinalidad
    for col, stats in report.categorical_stats.items():
        if int(stats["unique"]) > HIGH_CARDINALITY_THRESHOLD:
            add(
                col,
                f"Alta cardinalidad: {fmt_int(int(stats['unique']))} categorías únicas.",
                None,
                "Valorar agrupación de categorías raras o encoding adecuado en preprocesamiento.",
            )

    # H. Constantes
    for name, value in report.constant_columns:
        add(
            name,
            f"Variable constante (único valor: {value!r}).",
            total,
            "Candidata a exclusión en la selección de variables (no aporta información).",
        )

    # I. Geográficas
    for col, stats in report.geo_stats.items():
        if stats["nulls"] > 0:
            add(
                col,
                "Coordenadas nulas.",
                stats["nulls"],
                "Decidir imputación (p. ej. por ciudad/estado) o exclusión en limpieza.",
            )
        if stats["invalid"] > 0:
            low, high = COORD_COLUMNS[col]
            add(
                col,
                f"Coordenadas fuera del rango válido [{low}, {high}].",
                stats["invalid"],
                "Revisar errores de captura; corregir o excluir registros en limpieza.",
            )

    return issues


# ---------------------------------------------------------------------------
# Generación del informe Markdown
# ---------------------------------------------------------------------------


def section_general(report: ValidationReport) -> str:
    rows = [[name, typ] for name, typ in report.columns]
    return (
        "## 1. Resumen general del dataset\n\n"
        f"- **Total de registros:** {fmt_int(report.total_rows)}\n"
        f"- **Total de columnas:** {report.num_columns}\n"
        f"- **Archivos Parquet:** {len(report.files)}\n\n"
        + table(["Columna", "Tipo"], rows)
    )


def section_schema(report: ValidationReport) -> str:
    match_text = (
        "Todos los archivos Parquet tienen el mismo esquema."
        if report.schemas_match
        else "⚠️ Los archivos Parquet NO tienen el mismo esquema (ver detalle)."
    )
    expected_text = (
        "Todas las columnas esperadas están presentes."
        if report.expected_columns_present
        else "⚠️ Faltan columnas esperadas: " + ", ".join(report.missing_columns) + "."
    )
    extra_text = (
        f"\nColumnas extra detectadas: {', '.join(report.extra_columns)}."
        if report.extra_columns
        else ""
    )
    file_rows = [
        [name, fmt_int(report.file_row_counts.get(name, 0)), len(schema)]
        for name, schema in sorted(report.schema_by_file.items())
    ]
    return (
        "## 2. Integridad del esquema\n\n"
        f"- {match_text}\n"
        f"- {expected_text}{extra_text}\n\n"
        + table(
            ["Archivo", "Registros", "Columnas"],
            file_rows,
        )
    )


def section_target(report: ValidationReport) -> str:
    rows: list[list[Any]] = []
    for value, n, percentage in report.severity_distribution:
        label = str(value) if value is not None else "NULL"
        valid = "Sí" if value is not None and int(value) in VALID_SEVERITY_VALUES else "No"
        rows.append([label, fmt_int(n), f"{percentage:.2f}%", valid])
    if report.severity_invalid_count > 0:
        invalid_note = (
            f"\n⚠️ Valores inesperados fuera de {{1, 2, 3, 4}}: "
            f"{fmt_int(report.severity_invalid_count)} registros en "
            f"{', '.join(str(v) for v in report.severity_invalid_values)}."
        )
    else:
        invalid_note = "\nNo se han detectado valores fuera de {1, 2, 3, 4}."
    return (
        "## 3. Validación del target (Severity)\n\n"
        f"- **Nulos en Severity:** {fmt_int(report.severity_nulls)} "
        f"({fmt_pct(pct(report.severity_nulls, report.total_rows))})\n"
        f"{invalid_note}\n\n"
        + table(["Severity", "Registros", "% sobre total", "¿Valor válido?"], rows)
    )


def section_duplicates(report: ValidationReport) -> str:
    total = report.total_rows
    return (
        "## 4. Duplicados\n\n"
        + table(
            ["Comprobación", "Registros", "% sobre total"],
            [
                ["IDs nulos", fmt_int(report.null_id_records),
                 fmt_pct(pct(report.null_id_records, total))],
                ["IDs distintos", fmt_int(report.distinct_ids),
                 fmt_pct(pct(report.distinct_ids, total))],
                ["Registros con ID duplicado (exceso)",
                 fmt_int(report.duplicate_id_records),
                 fmt_pct(pct(report.duplicate_id_records, total))],
                ["Filas completamente duplicadas",
                 fmt_int(report.duplicate_full_rows),
                 fmt_pct(pct(report.duplicate_full_rows, total))],
            ],
        )
        + "\n\nNo se elimina ningún duplicado en esta etapa; quedan documentados "
        "para la fase de limpieza."
    )


def section_nulls(report: ValidationReport) -> str:
    rows = [
        [name, fmt_int(count), f"{percentage:.2f}%"]
        for name, count, percentage in report.null_stats
    ]
    without_nulls = [name for name, count, _ in report.null_stats if count == 0]
    high_nulls = [
        name
        for name, _, percentage in report.null_stats
        if percentage >= HIGH_NULL_RATIO_THRESHOLD_PCT
    ]
    notes: list[str] = []
    if high_nulls:
        notes.append(
            "Columnas con proporción elevada de nulos (≥50%): "
            + ", ".join(high_nulls)
            + "."
        )
    if without_nulls:
        notes.append(
            "Columnas sin ningún valor nulo: " + ", ".join(without_nulls) + "."
        )
    note_text = ("\n\n" + "\n".join(notes)) if notes else ""
    return (
        "## 5. Valores nulos\n\n"
        "Resumen ordenado de mayor a menor porcentaje de nulos:"
        f"{note_text}\n\n"
        + table(["Columna", "Nulos", "% nulos"], rows)
    )


def section_numeric(report: ValidationReport) -> str:
    rows: list[list[Any]] = []
    for col in NUMERIC_COLUMNS:
        s = report.numeric_stats.get(col, {})
        low, high = REASONABLE_RANGES.get(col, (None, None))
        rows.append(
            [
                col,
                fmt_num(s.get("min")),
                fmt_num(s.get("mean")),
                fmt_num(s.get("median")),
                fmt_num(s.get("std")),
                fmt_num(s.get("q25")),
                fmt_num(s.get("q75")),
                fmt_num(s.get("q95")),
                fmt_num(s.get("max")),
                fmt_int(int(s.get("out_of_range", 0))),
                f"[{low}, {high}]",
            ]
        )
    return (
        "## 6. Estadísticas numéricas\n\n"
        "La última columna de sospechosos cuenta valores fuera del rango "
        "razonable indicado a la derecha; solo se marcan, no se corrigen.\n\n"
        + table(
            [
                "Columna", "Mínimo", "Media", "Mediana", "Desv. típica",
                "P25", "P75", "P95", "Máximo", "Sospechosos", "Rango razonable",
            ],
            rows,
        )
    )


def section_temporal(report: ValidationReport) -> str:
    t = report.temporal
    total = report.total_rows
    if not t:
        return "## 7. Consistencia temporal\n\nSin datos temporales."
    rows = [
        ["Start_Time nulos", fmt_int(int(t["null_start"])),
         fmt_pct(pct(int(t["null_start"]), total))],
        ["Start_Time no interpretables como fecha", fmt_int(int(t["invalid_start"])),
         fmt_pct(pct(int(t["invalid_start"]), total))],
        ["End_Time nulos", fmt_int(int(t["null_end"])),
         fmt_pct(pct(int(t["null_end"]), total))],
        ["End_Time no interpretables como fecha", fmt_int(int(t["invalid_end"])),
         fmt_pct(pct(int(t["invalid_end"]), total))],
        ["End_Time < Start_Time", fmt_int(int(t["end_before_start"])),
         fmt_pct(pct(int(t["end_before_start"]), total))],
        ["Fecha mínima de inicio", str(t["min_start"]), ""],
        ["Fecha máxima de inicio", str(t["max_start"]), ""],
        ["Fecha mínima de fin", str(t["min_end"]), ""],
        ["Fecha máxima de fin", str(t["max_end"]), ""],
    ]
    return (
        "## 7. Consistencia temporal\n\n"
        + table(["Comprobación", "Registros / valor", "% sobre total"], rows)
    )


def section_categorical(report: ValidationReport) -> str:
    parts: list[str] = ["## 8. Cardinalidad categórica\n"]
    for col in CATEGORICAL_COLUMNS:
        stats = report.categorical_stats.get(col, {})
        unique = int(stats.get("unique", 0))
        flag = " ⚠️ alta cardinalidad" if unique > HIGH_CARDINALITY_THRESHOLD else ""
        parts.append(f"\n### {col}\n\n- **Categorías únicas:** {fmt_int(unique)}{flag}\n")
        top_rows = [
            [value, fmt_int(n), f"{percentage:.2f}%"]
            for value, n, percentage in stats.get("top", [])
        ]
        if top_rows:
            parts.append(
                "\nCategorías más frecuentes:\n\n"
                + table(["Valor", "Registros", "% sobre total"], top_rows)
                + "\n"
            )
    return "\n".join(parts)


def section_constant(report: ValidationReport) -> str:
    if not report.constant_columns:
        return (
            "## 9. Variables constantes\n\n"
            "No se han encontrado columnas con un único valor distinto."
        )
    rows = [[name, value] for name, value in report.constant_columns]
    return (
        "## 9. Variables constantes\n\n"
        "Columnas sin variabilidad (candidatas a exclusión posterior):\n\n"
        + table(["Columna", "Valor único"], rows)
    )


def section_geo(report: ValidationReport) -> str:
    rows: list[list[Any]] = []
    for col, (low, high) in COORD_COLUMNS.items():
        s = report.geo_stats.get(col, {"nulls": 0, "invalid": 0, "valid": 0})
        rows.append(
            [
                col,
                f"[{low}, {high}]",
                fmt_int(s["nulls"]),
                fmt_int(s["invalid"]),
                fmt_int(s["valid"]),
            ]
        )
    return (
        "## 10. Validación geográfica\n\n"
        + table(
            ["Columna", "Rango válido", "Nulos", "Inválidas", "Válidas"],
            rows,
        )
    )


def section_issues(report: ValidationReport) -> str:
    issues = report.issues
    if not issues:
        return (
            "## 11. Problemas encontrados y decisiones pendientes\n\n"
            "No se han detectado problemas."
        )
    rows: list[list[Any]] = [
        [
            issue.variable,
            fmt_int(issue.affected_records)
            if issue.affected_records is not None else "—",
            fmt_pct(issue.affected_pct) if issue.affected_pct is not None else "—",
            issue.description,
            issue.suggested_action,
        ]
        for issue in issues
    ]
    return (
        "## 11. Problemas encontrados y decisiones pendientes\n\n"
        + table(
            [
                "Variable afectada",
                "Registros afectados",
                "% sobre el dataset",
                "Descripción del problema",
                "Posible acción en etapa posterior",
            ],
            rows,
        )
    )


def build_markdown(report: ValidationReport) -> str:
    """Ensambla las 11 secciones del informe en un único documento."""
    sections = [
        "# Informe de validación de datos — US Accidents",
        "",
        (
            "Generado por `src/validate_data.py`. Etapa exclusivamente de "
            "inspección: no se ha modificado el dataset, no se han eliminado "
            "registros ni imputado valores."
        ),
        "",
        section_general(report),
        "",
        section_schema(report),
        "",
        section_target(report),
        "",
        section_duplicates(report),
        "",
        section_nulls(report),
        "",
        section_numeric(report),
        "",
        section_temporal(report),
        "",
        section_categorical(report),
        "",
        section_constant(report),
        "",
        section_geo(report),
        "",
        section_issues(report),
        "",
    ]
    return "\n".join(sections)


def write_report(report: ValidationReport, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(build_markdown(report), encoding="utf-8")
    log_progress(f"Informe generado: {path}")


# ---------------------------------------------------------------------------
# Punto de entrada
# ---------------------------------------------------------------------------


def run_validation(data_glob: Path = DATA_GLOB, report_path: Path = REPORT_PATH) -> ValidationReport:
    """Ejecuta todas las comprobaciones (A–I) y genera el informe."""
    log_progress(f"Dataset: {data_glob}")
    files = discover_files(data_glob)
    source = f"read_parquet('{data_glob.as_posix()}')"

    con = duckdb.connect()
    try:
        report = ValidationReport()
        check_general_integrity(con, source, files, report)
        validate_target(con, source, report)
        validate_duplicates(con, source, report.columns, report)
        validate_nulls(con, source, report.columns, report)
        validate_numeric(con, source, report)
        validate_temporal(con, source, report)
        validate_categorical(con, source, report)
        validate_constant_columns(con, source, report.columns, report)
        validate_geography(con, source, report)
        report.issues = build_issues(report)
    except duckdb.Error as exc:
        raise RuntimeError(f"Error de lectura/consulta DuckDB: {exc}") from exc
    finally:
        con.close()

    write_report(report, report_path)
    return report


def main() -> int:
    try:
        run_validation()
    except (FileNotFoundError, RuntimeError) as exc:
        log.error("ERROR: %s", exc)
        return 1
    log_progress("Validación completada correctamente.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
