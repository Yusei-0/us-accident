import duckdb

DATA_PATH = "data/raw/data/*.parquet"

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