"""EDA rápido del dataset procesado (train/validation/test tras el split).

Versión adaptada de inspect_data.py a las 29 columnas que sobrevivieron a
la limpieza: ya no se usan ID, End_Time ni Wind_Chill(F) (eliminadas).
Lee data/processed/*.parquet con DuckDB y genera los gráficos en
reports/inspect_processed/ (separados del EDA general del dataset crudo).

Uso (desde la raíz del proyecto):

    uv run python src/inspect/inspect_processed.py
"""

from pathlib import Path

import duckdb
import matplotlib.pyplot as plt

from src.constants import (
    CLEAN_COLUMNS,
    CLEAN_NUMERIC_COLUMNS,
    INSPECT_PROCESSED_REPORTS_DIR,
    PROCESSED_GLOB,
    START_TIME_COLUMN,
    TEST_PATH,
    TRAIN_PATH,
    VALIDATION_PATH,
)

DATA_PATH = PROCESSED_GLOB.as_posix()
SPLIT_FILES: dict[str, Path] = {
    "train": TRAIN_PATH,
    "validation": VALIDATION_PATH,
    "test": TEST_PATH,
}

# Carpeta propia del EDA procesado (no se mezcla con el general del crudo).
REPORTS_DIR = INSPECT_PROCESSED_REPORTS_DIR
REPORTS_DIR.mkdir(parents=True, exist_ok=True)

con = duckdb.connect()

result = con.execute(
    f"""
    DESCRIBE
    SELECT *
    FROM read_parquet('{DATA_PATH}')
    """
).fetchdf()

print(result.to_string(index=False))


# Total de registros
total_rows = con.execute(
    f"""
    SELECT COUNT(*)
    FROM read_parquet('{DATA_PATH}')
    """
).fetchone()[0]

print(f"\nTotal de registros: {total_rows:,}")


# Distribución de Severity
severity = con.execute(
    f"""
    SELECT
        Severity,
        COUNT(*) AS total,
        ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2) AS percentage
    FROM read_parquet('{DATA_PATH}')
    GROUP BY Severity
    ORDER BY Severity
    """
).fetchdf()

print("\nDistribución de Severity:")
print(severity.to_string(index=False))


# Registros por partición y solape cronológico entre ellas
# (ID ya no existe tras la limpieza: train/validation/test deben
# repartirse el tiempo sin solaparse).
partition_ranges: dict[str, tuple] = {}
for name, path in SPLIT_FILES.items():
    if not path.exists():
        print(f"\nPartición no encontrada: {name} ({path})")
        continue
    src = f"read_parquet('{path.as_posix()}')"
    n_rows, min_ts, max_ts = con.execute(
        f'SELECT COUNT(*), MIN("{START_TIME_COLUMN}"), MAX("{START_TIME_COLUMN}") '
        f"FROM {src}"
    ).fetchone()
    partition_ranges[name] = (int(n_rows), min_ts, max_ts)
    print(f"\n{name}: {n_rows:,} registros | {START_TIME_COLUMN} en [{min_ts}, {max_ts}]")

ordered = [partition_ranges[k] for k in ("train", "validation", "test")
           if k in partition_ranges]
for i in range(len(ordered) - 1):
    overlap = ordered[i][2] > ordered[i + 1][1]
    print(f"Solape cronológico partición {i}->{i + 1}: {'SÍ ⚠️' if overlap else 'no'}")


# Filas completamente duplicadas en las columnas conservadas
dup_cols = ", ".join(f'"{c}"' for c in CLEAN_COLUMNS)
duplicates = con.execute(
    f"SELECT COUNT(*) FROM (SELECT DISTINCT {dup_cols} FROM read_parquet('{DATA_PATH}'))"
).fetchone()[0]
print(
    f"\nFilas duplicadas (todas las columnas): "
    f"{total_rows - duplicates:,} ({(total_rows - duplicates) / total_rows * 100:.2f}%)"
)



# Missing values by column

columns = con.execute(
    f"""
    DESCRIBE
    SELECT * FROM read_parquet('{DATA_PATH}')
    """
).fetchdf()["column_name"].tolist()

missing_query = ", ".join(
    f'COUNT(*) FILTER (WHERE "{col}" IS NULL) AS "{col}"'
    for col in columns
)

missing = con.execute(
    f"""
    SELECT {missing_query}
    FROM read_parquet('{DATA_PATH}')
    """
).fetchdf().T.reset_index()

missing.columns = ["column", "missing_count"]

missing["missing_percentage"] = (
    missing["missing_count"] / total_rows * 100
)

missing = missing.sort_values(
    "missing_percentage",
    ascending=False
)

print("\nMissing values by column:")
print(missing.to_string(index=False))


# Rows without any NULL values

complete_condition = " AND ".join(
    f'"{col}" IS NOT NULL'
    for col in columns
)

complete_rows = con.execute(
    f"""
    SELECT COUNT(*)
    FROM read_parquet('{DATA_PATH}')
    WHERE {complete_condition}
    """
).fetchone()[0]

print("\nComplete rows:")
print(f"Total complete rows: {complete_rows:,}")
print(f"Total incomplete rows: {total_rows - complete_rows:,}")
print(f"Complete rows percentage: {complete_rows / total_rows * 100:.2f}%")


# Unique values by column

unique_query = ", ".join(
    f'COUNT(DISTINCT "{col}") AS "{col}"'
    for col in columns
)

unique_values = con.execute(
    f"""
    SELECT {unique_query}
    FROM read_parquet('{DATA_PATH}')
    """
).fetchdf().T.reset_index()

unique_values.columns = ["column", "unique_count"]

unique_values = unique_values.sort_values(
    "unique_count",
    ascending=False
)

print("\nUnique values by column:")
print(unique_values.to_string(index=False))

# Numerical features statistics
# (Wind_Chill(F) fue eliminada en la limpieza; se usan solo las numéricas
# conservadas, definidas en src/constants/columns.py)
numeric_columns = CLEAN_NUMERIC_COLUMNS

stats_query = ", ".join(
    expression
    for col in numeric_columns
    for expression in [
        f'ROUND(MIN("{col}"), 2) AS "{col}_min"',
        f'ROUND(AVG("{col}"), 2) AS "{col}_mean"',
        f'ROUND(STDDEV_SAMP("{col}"), 2) AS "{col}_std"',
        f'ROUND(approx_quantile("{col}", 0.25), 2) AS "{col}_q25"',
        f'ROUND(approx_quantile("{col}", 0.50), 2) AS "{col}_median"',
        f'ROUND(approx_quantile("{col}", 0.75), 2) AS "{col}_q75"',
        f'ROUND(approx_quantile("{col}", 0.95), 2) AS "{col}_q95"',
        f'ROUND(MAX("{col}"), 2) AS "{col}_max"',
    ]
)

stats = con.execute(
    f"""
    SELECT {stats_query}
    FROM read_parquet('{DATA_PATH}')
    """
).fetchdf()

stats = stats.T.reset_index()
stats.columns = ["statistic", "value"]

print("\nNumerical features statistics:")
print(stats.to_string(index=False))

# Temporal analysis (End_Time ya no existe tras la limpieza:
# solo se puede validar Start_Time)
temporal_query = f"""
    WITH parsed AS (
        SELECT
            TRY_CAST("{START_TIME_COLUMN}" AS TIMESTAMP) AS start_ts
        FROM read_parquet('{DATA_PATH}')
    )
    SELECT
        COUNT(*) AS total_rows,
        COUNT(start_ts) AS valid_dates,
        COUNT(*) - COUNT(start_ts) AS invalid_dates,
        MIN(start_ts) AS earliest_date,
        MAX(start_ts) AS latest_date
    FROM parsed
"""

temporal_summary = con.execute(temporal_query).fetchdf()

print("\nTemporal summary:")
print(temporal_summary.to_string(index=False))

# Accidents by hour

hour_distribution = con.execute(
    f"""
    WITH parsed AS (
        SELECT TRY_CAST(Start_Time AS TIMESTAMP) AS start_ts
        FROM read_parquet('{DATA_PATH}')
    )
    SELECT
        EXTRACT(HOUR FROM start_ts)::INTEGER AS hour,
        COUNT(*) AS total,
        ROUND(
            COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (),
            2
        ) AS percentage
    FROM parsed
    WHERE start_ts IS NOT NULL
    GROUP BY hour
    ORDER BY hour
    """
).fetchdf()

print("\nAccidents by hour:")
print(hour_distribution.to_string(index=False))

# Accidents by month

month_distribution = con.execute(
    f"""
    WITH parsed AS (
        SELECT TRY_CAST(Start_Time AS TIMESTAMP) AS start_ts
        FROM read_parquet('{DATA_PATH}')
    )
    SELECT
        EXTRACT(MONTH FROM start_ts)::INTEGER AS month,
        COUNT(*) AS total,
        ROUND(
            COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (),
            2
        ) AS percentage
    FROM parsed
    WHERE start_ts IS NOT NULL
    GROUP BY month
    ORDER BY month
    """
).fetchdf()

print("\nAccidents by month:")
print(month_distribution.to_string(index=False))


# ============================================================
# DATA VISUALIZATION
# ============================================================


# 1. Severity distribution
plt.figure(figsize=(9, 5))

plt.bar(
    severity["Severity"].astype(str),
    severity["total"],
)

plt.title("Distribution of Accident Severity")
plt.xlabel("Severity")
plt.ylabel("Number of accidents")
plt.grid(axis="y", alpha=0.3)

for i, value in enumerate(severity["total"]):
    plt.text(i, value, f"{value:,}", ha="center", va="bottom")

plt.tight_layout()
plt.savefig(REPORTS_DIR / "severity_distribution.png", dpi=150)
plt.show()


# 2. Missing values by column
missing_plot = (
    missing[missing["missing_percentage"] > 0]
    .sort_values("missing_percentage", ascending=True)
)

plt.figure(figsize=(10, 7))

plt.barh(
    missing_plot["column"],
    missing_plot["missing_percentage"],
)

plt.title("Missing Values by Feature")
plt.xlabel("Missing values (%)")
plt.ylabel("Feature")
plt.grid(axis="x", alpha=0.3)

plt.tight_layout()
plt.savefig(REPORTS_DIR / "missing_values.png", dpi=150)
plt.show()


# 3. Accidents by hour
plt.figure(figsize=(10, 5))

plt.plot(
    hour_distribution["hour"],
    hour_distribution["total"],
    marker="o",
)

plt.title("Accidents by Hour of Day")
plt.xlabel("Hour")
plt.ylabel("Number of accidents")
plt.xticks(range(24))
plt.grid(alpha=0.3)

plt.tight_layout()
plt.savefig(REPORTS_DIR / "accidents_by_hour.png", dpi=150)
plt.show()


# 4. Accidents by month
month_names = [
    "Jan", "Feb", "Mar", "Apr",
    "May", "Jun", "Jul", "Aug",
    "Sep", "Oct", "Nov", "Dec",
]

plt.figure(figsize=(10, 5))

plt.bar(
    month_distribution["month"],
    month_distribution["total"],
)

plt.title("Accidents by Month")
plt.xlabel("Month")
plt.ylabel("Number of accidents")
plt.xticks(range(1, 13), month_names)
plt.grid(axis="y", alpha=0.3)

plt.tight_layout()
plt.savefig(REPORTS_DIR / "accidents_by_month.png", dpi=150)
plt.show()


# 5. Numeric features distributions
sample_query = f"""
    SELECT
        {", ".join(f'"{col}"' for col in numeric_columns)}
    FROM read_parquet('{DATA_PATH}')
    USING SAMPLE 100000 ROWS
"""

numeric_sample = con.execute(sample_query).fetchdf()

# 9 columnas numéricas conservadas -> rejilla 3x3
fig, axes = plt.subplots(3, 3, figsize=(16, 12))

for ax, column in zip(axes.flat, numeric_columns):
    values = numeric_sample[column].dropna()

    ax.hist(values, bins=40)
    ax.set_title(column)
    ax.set_xlabel("Value")
    ax.set_ylabel("Frequency")
    ax.grid(axis="y", alpha=0.2)

plt.suptitle("Numerical Features Distributions", fontsize=15)
plt.tight_layout()

plt.savefig(REPORTS_DIR / "numeric_distributions.png", dpi=150)
plt.show()


# 6. Correlation matrix
correlation_matrix = numeric_sample.corr(numeric_only=True)

fig, ax = plt.subplots(figsize=(11, 8))

image = ax.imshow(
    correlation_matrix,
    cmap="coolwarm",
    vmin=-1,
    vmax=1,
)

fig.colorbar(image, ax=ax, label="Correlation")

ax.set_xticks(range(len(numeric_columns)))
ax.set_yticks(range(len(numeric_columns)))

ax.set_xticklabels(numeric_columns, rotation=45, ha="right")
ax.set_yticklabels(numeric_columns)

for i in range(len(numeric_columns)):
    for j in range(len(numeric_columns)):
        ax.text(
            j,
            i,
            f"{correlation_matrix.iloc[i, j]:.2f}",
            ha="center",
            va="center",
            fontsize=8,
        )

ax.set_title("Correlation Matrix - Numerical Features")

plt.tight_layout()
plt.savefig(REPORTS_DIR / "numeric_correlation.png", dpi=150)
plt.show()


print("\nAll visualizations generated successfully!")


REPORTS_DIR.mkdir(parents=True, exist_ok=True)

SEVERITY_CLASSES = [1, 2, 3, 4]


# ------------------------------------------------------------
# 1. Severity distribution by hour
# ------------------------------------------------------------

severity_hour_query = f"""
    WITH parsed AS (
        SELECT
            TRY_CAST(Start_Time AS TIMESTAMP) AS start_ts,
            Severity
        FROM read_parquet('{DATA_PATH}')
    )
    SELECT
        EXTRACT(HOUR FROM start_ts)::INTEGER AS hour,
        Severity,
        COUNT(*) AS total
    FROM parsed
    WHERE start_ts IS NOT NULL
    GROUP BY hour, Severity
    ORDER BY hour, Severity
"""

severity_hour = con.execute(
    severity_hour_query
).fetchdf()

hour_counts = (
    severity_hour.pivot(
        index="hour",
        columns="Severity",
        values="total",
    )
    .fillna(0)
    .reindex(columns=SEVERITY_CLASSES, fill_value=0)
)

hour_percentages = (
    hour_counts.div(hour_counts.sum(axis=1), axis=0) * 100
)


# Chart 1: Number of accidents by severity and hour

ax = hour_counts.plot(
    kind="bar",
    stacked=True,
    figsize=(14, 6),
    width=0.8,
)

ax.set_title("Accident Severity Distribution by Hour")
ax.set_xlabel("Hour of Day")
ax.set_ylabel("Number of Accidents")
ax.set_xticklabels(hour_counts.index, rotation=0)
ax.legend(title="Severity")
ax.grid(axis="y", alpha=0.3)

plt.tight_layout()
plt.savefig(
    REPORTS_DIR / "severity_by_hour_counts.png",
    dpi=150,
)
plt.show()
plt.close()


# Chart 2: Percentage of severity by hour

ax = hour_percentages.plot(
    kind="bar",
    stacked=True,
    figsize=(14, 6),
    width=0.8,
)

ax.set_title("Severity Percentage by Hour")
ax.set_xlabel("Hour of Day")
ax.set_ylabel("Percentage of Accidents (%)")
ax.set_ylim(0, 100)
ax.set_xticklabels(hour_percentages.index, rotation=0)
ax.legend(title="Severity")
ax.grid(axis="y", alpha=0.3)

plt.tight_layout()
plt.savefig(
    REPORTS_DIR / "severity_by_hour_percentage.png",
    dpi=150,
)
plt.show()
plt.close()


# ------------------------------------------------------------
# 2. Severity distribution by month
# ------------------------------------------------------------

severity_month_query = f"""
    WITH parsed AS (
        SELECT
            TRY_CAST(Start_Time AS TIMESTAMP) AS start_ts,
            Severity
        FROM read_parquet('{DATA_PATH}')
    )
    SELECT
        EXTRACT(MONTH FROM start_ts)::INTEGER AS month,
        Severity,
        COUNT(*) AS total
    FROM parsed
    WHERE start_ts IS NOT NULL
    GROUP BY month, Severity
    ORDER BY month, Severity
"""

severity_month = con.execute(
    severity_month_query
).fetchdf()

month_counts = (
    severity_month.pivot(
        index="month",
        columns="Severity",
        values="total",
    )
    .fillna(0)
    .reindex(
        index=range(1, 13),
        columns=SEVERITY_CLASSES,
        fill_value=0,
    )
)

month_percentages = (
    month_counts.div(month_counts.sum(axis=1), axis=0) * 100
)

month_names = [
    "Jan", "Feb", "Mar", "Apr",
    "May", "Jun", "Jul", "Aug",
    "Sep", "Oct", "Nov", "Dec",
]


# Chart 3: Number of accidents by severity and month

ax = month_counts.plot(
    kind="bar",
    stacked=True,
    figsize=(12, 6),
    width=0.8,
)

ax.set_title("Accident Severity Distribution by Month")
ax.set_xlabel("Month")
ax.set_ylabel("Number of Accidents")
ax.set_xticklabels(month_names, rotation=0)
ax.legend(title="Severity")
ax.grid(axis="y", alpha=0.3)

plt.tight_layout()
plt.savefig(
    REPORTS_DIR / "severity_by_month_counts.png",
    dpi=150,
)
plt.show()
plt.close()


# Chart 4: Percentage of severity by month

ax = month_percentages.plot(
    kind="bar",
    stacked=True,
    figsize=(12, 6),
    width=0.8,
)

ax.set_title("Severity Percentage by Month")
ax.set_xlabel("Month")
ax.set_ylabel("Percentage of Accidents (%)")
ax.set_ylim(0, 100)
ax.set_xticklabels(month_names, rotation=0)
ax.legend(title="Severity")
ax.grid(axis="y", alpha=0.3)

plt.tight_layout()
plt.savefig(
    REPORTS_DIR / "severity_by_month_percentage.png",
    dpi=150,
)
plt.show()
plt.close()


print("\nSeverity visualizations generated successfully!")
