"""Local DuckDB execution helpers; no extension/network acquisition during preprocessing."""

import csv
import gzip
import os
from pathlib import Path

import duckdb

from src.common.config import DataConfig, project_path


def literal(value) -> str:
    return "'" + str(value).replace("'", "''") + "'"


def connect(config: DataConfig, temporary_dir: Path | None = None):
    temporary_dir = temporary_dir or project_path(config.duckdb_temp_dir)
    temporary_dir.mkdir(parents=True, exist_ok=True)
    return duckdb.connect(
        config={
            "memory_limit": config.duckdb_memory_limit,
            "threads": config.duckdb_threads,
            "temp_directory": str(temporary_dir),
            "max_temp_directory_size": config.duckdb_max_temp_size,
            "autoinstall_known_extensions": "false",
            "autoload_known_extensions": "false",
            "preserve_insertion_order": "true",
        }
    )


def raw_view(connection, name: str, path: Path, columns: list[str], *, imdb=False):
    opener = gzip.open if imdb else open
    with opener(path, "rt", encoding="utf-8-sig", newline="") as stream:
        header = next(
            csv.reader(
                stream,
                delimiter="\t" if imdb else ",",
                quoting=csv.QUOTE_NONE if imdb else csv.QUOTE_MINIMAL,
            )
        )
    if header != columns:
        raise ValueError(f"Header mismatch in {path.name}: {header}")
    schema = "{" + ",".join(f"{literal(col)}:'VARCHAR'" for col in columns) + "}"
    delimiter = literal("\t" if imdb else ",")
    quote = literal("" if imdb else '"')
    null = literal("\\N" if imdb else "")
    connection.execute(f"""CREATE OR REPLACE TEMP VIEW {name} AS SELECT * FROM read_csv(
        {literal(path)}, columns={schema}, header=true, auto_detect=false,
        delim={delimiter}, quote={quote}, escape={quote}, nullstr={null},
        parallel=false, strict_mode=true, ignore_errors=false, maximum_line_size=16777216)""")


def parquet_view(connection, name: str, path: Path):
    connection.execute(
        f"CREATE OR REPLACE TEMP VIEW {name} AS SELECT * FROM read_parquet({literal(path)})"
    )


def copy_parquet(connection, query: str, path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".partial")
    if temporary.exists():
        temporary.unlink()
    connection.execute(
        f"COPY ({query}) TO {literal(temporary)} "
        "(FORMAT PARQUET, COMPRESSION ZSTD, ROW_GROUP_SIZE 122880)"
    )
    os.replace(temporary, path)


def row(connection, query: str) -> dict:
    result = connection.execute(query)
    return dict(zip((col[0] for col in result.description), result.fetchone(), strict=True))


def zero(connection, query: str, label: str, checks: dict):
    count = connection.execute(query).fetchone()[0]
    checks[label] = count
    if count:
        raise ValueError(f"Data validation failed: {label} = {count}")


def unique(connection, table: str, keys: str, checks: dict):
    zero(
        connection,
        f"SELECT count(*) FROM (SELECT {keys} FROM {table} GROUP BY {keys} HAVING count(*) > 1)",
        f"{table}_duplicate_keys",
        checks,
    )
