"""Postgres warehouse with DuckDB as the analytical layer.

Writes go through psycopg (COPY / upserts); reads go through DuckDB's postgres
extension (`pg.<table>`), so feature queries are plain analytical SQL.
"""
from __future__ import annotations

import io
import os

import duckdb
import pandas as pd
import psycopg

PG_DSN = os.environ.get("ML_PG_DSN", "dbname=scoreline_ml")


def pg() -> psycopg.Connection:
    return psycopg.connect(PG_DSN, autocommit=True)


def duck() -> duckdb.DuckDBPyConnection:
    con = duckdb.connect()
    con.execute("INSTALL postgres; LOAD postgres;")
    con.execute(f"ATTACH '{PG_DSN}' AS pg (TYPE postgres, READ_ONLY);")
    return con


def query_df(sql: str) -> pd.DataFrame:
    con = duck()
    try:
        return con.execute(sql).fetchdf()
    finally:
        con.close()


def execute(sql: str, params: tuple | None = None) -> None:
    with pg() as conn, conn.cursor() as cur:
        cur.execute(sql, params)


def sql_type(dtype) -> str:
    if pd.api.types.is_datetime64_any_dtype(dtype):
        return "timestamptz"
    if pd.api.types.is_integer_dtype(dtype):
        return "bigint"
    if pd.api.types.is_float_dtype(dtype):
        return "double precision"
    if pd.api.types.is_bool_dtype(dtype):
        return "boolean"
    return "text"


def replace_table(df: pd.DataFrame, table: str) -> int:
    """Drop and recreate a table from the dataframe's dtypes, then COPY it in."""
    columns = ",\n  ".join(f"{name} {sql_type(df[name].dtype)}" for name in df.columns)
    with pg() as conn, conn.cursor() as cur:
        cur.execute(f"DROP TABLE IF EXISTS {table}")
        cur.execute(f"CREATE TABLE {table} (\n  {columns}\n)")
    return write_df(df, table, list(df.columns))


def write_df(df: pd.DataFrame, table: str, columns: list[str] | None = None) -> int:
    """Bulk COPY a dataframe into an existing table."""
    if df.empty:
        return 0
    columns = columns or list(df.columns)
    buf = io.StringIO()
    df[columns].to_csv(buf, index=False, header=False, na_rep="\\N")
    buf.seek(0)
    with pg() as conn, conn.cursor() as cur:
        with cur.copy(f"COPY {table} ({', '.join(columns)}) FROM STDIN WITH (FORMAT csv, NULL '\\N')") as copy:
            copy.write(buf.read())
    return len(df)
