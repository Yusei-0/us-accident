"""EDA rápido del dataset crudo (data/raw/data/*.parquet).

Genera los gráficos en reports/inspect_raw/ (separados del EDA del
dataset procesado, que va a reports/inspect_processed/).

Uso (desde la raíz del proyecto):

    uv run python src/inspect/inspect_data.py
"""

import duckdb
import matplotlib.pyplot as plt

from src.constants import DATA_GLOB, INSPECT_RAW_REPORTS_DIR

DATA_PATH = DATA_GLOB.as_posix()

# Carpeta propia del EDA general (no se mezcla con el procesado).
REPORTS_DIR = INSPECT_RAW_REPORTS_DIR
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


# Cantidad de IDs duplicados
duplicates = con.execute(
    f"""
    SELECT
        COUNT(*) - COUNT(DISTINCT ID)
    FROM read_parquet('{DATA_PATH}')
    """
).fetchone()[0]

print(f"\nIDs duplicados: {duplicates:,}")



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

numeric_columns = [
    "Distance(mi)",
    "Temperature(F)",
    "Wind_Chill(F)",
    "Humidity(%)",
    "Pressure(in)",
    "Visibility(mi)",
    "Wind_Speed(mph)",
    "Precipitation(in)",
]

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

# Temporal analysis

temporal_query = f"""
    WITH parsed AS (
        SELECT
            TRY_CAST(Start_Time AS TIMESTAMP) AS start_ts,
            TRY_CAST(End_Time AS TIMESTAMP) AS end_ts
        FROM read_parquet('{DATA_PATH}')
    )
    SELECT
        COUNT(*) AS total_rows,
        COUNT(start_ts) AS valid_dates,
        COUNT(*) - COUNT(start_ts) AS invalid_dates,
        MIN(start_ts) AS earliest_date,
        MAX(start_ts) AS latest_date,
        COUNT(*) FILTER (
            WHERE start_ts IS NOT NULL
            AND end_ts IS NOT NULL
            AND end_ts < start_ts
        ) AS invalid_time_order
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

fig, axes = plt.subplots(2, 4, figsize=(16, 9))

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


# REPORTS_DIR ya apunta a reports/inspect_raw/ (definido arriba desde constants).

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
