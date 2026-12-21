"""Day 5-6: Automated DuckDB Analytical SQL Runner & Exporter.

Parses named SQL queries from sql/*.sql (annotated with `-- @query_name: <name>`),
executes each query against data/processed/medicare_part_d_warehouse.duckdb in
read-only, RAM-safe mode, exports each result to:
  data/processed/sql_outputs/<query_name>.csv
and prints + saves an execution audit confirming zero SQL errors and exact row counts.
"""

from __future__ import annotations

import re
import sys
import time
from dataclasses import dataclass
from pathlib import Path

import duckdb


PROJECT_ROOT = Path(__file__).resolve().parent.parent
WAREHOUSE_PATH = PROJECT_ROOT / "data" / "processed" / "medicare_part_d_warehouse.duckdb"
SQL_DIR = PROJECT_ROOT / "sql"
OUTPUT_DIR = PROJECT_ROOT / "data" / "processed" / "sql_outputs"
EXEC_LOG_PATH = PROJECT_ROOT / "data" / "processed" / "day5_sql_execution_log.txt"

QUERY_HEADER_RE = re.compile(r"^--\s*@query_name:\s*([A-Za-z0-9_]+)\s*$")
TITLE_RE = re.compile(r"^--\s*@title:\s*(.+?)\s*$")


@dataclass(frozen=True)
class NamedQuery:
    source_file: str
    query_name: str
    title: str
    sql: str


def parse_sql_file(sql_path: Path) -> list[NamedQuery]:
    """Split a .sql file into NamedQuery objects using `-- @query_name:` annotations."""
    lines = sql_path.read_text(encoding="utf-8").splitlines()
    blocks: list[tuple[str, str, list[str]]] = []
    current_name: str | None = None
    current_title: str = ""
    current_lines: list[str] = []

    for line in lines:
        m_name = QUERY_HEADER_RE.match(line.strip())
        if m_name:
            if current_name is not None:
                blocks.append((current_name, current_title, current_lines))
            current_name = m_name.group(1)
            current_title = ""
            current_lines = [line]
            continue

        m_title = TITLE_RE.match(line.strip())
        if m_title and current_name is not None and not current_title:
            current_title = m_title.group(1)

        if current_name is not None:
            current_lines.append(line)

    if current_name is not None:
        blocks.append((current_name, current_title, current_lines))

    queries: list[NamedQuery] = []
    for name, title, q_lines in blocks:
        # Strip leading/trailing whitespace and trailing semicolon for clean execution
        raw_sql = "\n".join(q_lines).strip()
        sql_body = raw_sql.rstrip().rstrip(";").strip()
        if not sql_body:
            raise ValueError(f"Empty SQL body for query '{name}' in {sql_path.name}")
        queries.append(
            NamedQuery(
                source_file=sql_path.name,
                query_name=name,
                title=title or name,
                sql=sql_body,
            )
        )
    return queries


def main() -> int:
    if not WAREHOUSE_PATH.exists():
        print(f"[ERROR] DuckDB warehouse not found: {WAREHOUSE_PATH}")
        print("Run scripts/02_build_clean_warehouse.py first.")
        return 1

    sql_files = sorted(SQL_DIR.glob("*.sql"))
    if not sql_files:
        print(f"[ERROR] No .sql files found in {SQL_DIR}")
        return 1

    all_queries: list[NamedQuery] = []
    seen_names: set[str] = set()
    for sql_file in sql_files:
        parsed = parse_sql_file(sql_file)
        for q in parsed:
            if q.query_name in seen_names:
                raise ValueError(f"Duplicate @query_name '{q.query_name}' across SQL files")
            seen_names.add(q.query_name)
            all_queries.append(q)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    # Remove stale CSVs so sql_outputs matches current SQL definitions 1-to-1
    for old_csv in OUTPUT_DIR.glob("*.csv"):
        old_csv.unlink()

    con = duckdb.connect(str(WAREHOUSE_PATH), read_only=True)
    con.execute("SET memory_limit = '3GB'")
    con.execute("SET threads = 4")
    con.execute("SET preserve_insertion_order = false")

    summary_lines = [
        "=" * 105,
        "MEDICARE PART D ANALYTICS - SQL EXECUTION AUDIT",
        f"Warehouse: {WAREHOUSE_PATH}",
        f"Queries discovered: {len(all_queries)} across {len(sql_files)} SQL files",
        "=" * 105,
        f"{'#':>2} | {'SQL File':<34} | {'Query Name':<44} | {'Rows':>5} | {'Cols':>4} | {'Time(ms)':>8} | Status",
        "-" * 105,
    ]

    total_start = time.perf_counter()
    failures = 0
    try:
        for idx, q in enumerate(all_queries, start=1):
            q_start = time.perf_counter()
            try:
                df = con.execute(q.sql).fetchdf()
                elapsed_ms = (time.perf_counter() - q_start) * 1000.0
                if len(df) == 0:
                    raise ValueError("Query returned 0 rows")

                out_csv = OUTPUT_DIR / f"{q.query_name}.csv"
                df.to_csv(out_csv, index=False)

                summary_lines.append(
                    f"{idx:>2} | {q.source_file:<34} | {q.query_name:<44} | "
                    f"{len(df):>5,} | {len(df.columns):>4} | {elapsed_ms:>8.1f} | PASS"
                )
            except Exception as exc:
                failures += 1
                elapsed_ms = (time.perf_counter() - q_start) * 1000.0
                summary_lines.append(
                    f"{idx:>2} | {q.source_file:<34} | {q.query_name:<44} | "
                    f"{0:>5} | {0:>4} | {elapsed_ms:>8.1f} | FAIL: {exc}"
                )
    finally:
        con.close()

    total_elapsed = time.perf_counter() - total_start
    summary_lines.extend(
        [
            "-" * 105,
            f"Completed {len(all_queries)} queries in {total_elapsed:.2f}s | Passed: {len(all_queries) - failures} | Failed: {failures}",
            f"Exported CSV outputs directory: {OUTPUT_DIR}",
        ]
    )

    report = "\n".join(summary_lines)
    EXEC_LOG_PATH.write_text(report, encoding="utf-8")
    print(report)
    print(f"\nSaved SQL execution log: {EXEC_LOG_PATH}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
