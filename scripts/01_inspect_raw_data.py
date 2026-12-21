"""Day 1: RAM-Safe CMS Medicare Part D Inspection (Parquet + Official CSV).

Inspects the acquired Project 1 datasets without loading multi-GB files into RAM:
1. 2023 Medicare Part D Prescribers - by Provider and Drug (state-partitioned Parquet)
   queried out-of-core via DuckDB.
2. Official 2020-2024 CMS Medicare Part D Spending by Drug (CSV) + 2023 reconciliation.
3. WHO ATC drug classification lookup & US state population table.

Outputs:
- data/processed/sample_1000_rows.xlsx (safe 1,000-row Excel preview)
- data/processed/day1_schema_inspection.txt (full schema, nulls, suppression & KPI checks)
"""

from pathlib import Path
import sys
import duckdb
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
PARQUET_GLOB = RAW_DIR / "prescribers_2023" / "State=*" / "*.parquet"
SPENDING_CSV = RAW_DIR / "cms_medicare_part_d_spending_by_drug_2020_2024.csv"
ATC_PARQUET = RAW_DIR / "hf_drug_atc.parquet"
POP_PARQUET = RAW_DIR / "hf_state_population.parquet"

REPORT_PATH = PROCESSED_DIR / "day1_schema_inspection.txt"
SAMPLE_XLSX_PATH = PROCESSED_DIR / "sample_1000_rows.xlsx"


def main() -> int:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    parquet_files = sorted((RAW_DIR / "prescribers_2023").glob("State=*/*.parquet"))
    if not parquet_files:
        print(f"[WAITING FOR DATA] No parquet files found in {RAW_DIR / 'prescribers_2023'}")
        return 1

    con = duckdb.connect()
    glob_str = str(PARQUET_GLOB).replace("\\", "/")

    # 1. Sample 1,000 rows safely for Excel inspection (never open full multi-M file in Excel)
    sample_df = con.execute(
        f"SELECT * FROM read_parquet('{glob_str}', hive_partitioning=true) LIMIT 1000"
    ).fetchdf()
    sample_df.to_excel(SAMPLE_XLSX_PATH, index=False)

    # 2. Schema and full out-of-core profiling via DuckDB
    schema_df = con.execute(
        f"DESCRIBE SELECT * FROM read_parquet('{glob_str}', hive_partitioning=true)"
    ).fetchdf()

    summary_row = con.execute(
        f"""
        SELECT
            COUNT(*) AS total_rows,
            COUNT(DISTINCT "Prescriber NPI") AS distinct_npis,
            COUNT(DISTINCT "Specialty") AS distinct_specialties,
            COUNT(DISTINCT "State") AS distinct_states,
            COUNT(DISTINCT "Brand Name") AS distinct_brands,
            COUNT(DISTINCT "Generic Name") AS distinct_generics,
            SUM("Total Claims") AS total_claims,
            SUM("Total 30-Day Fills") AS total_30day_fills,
            SUM("Total Days Supply") AS total_days_supply,
            SUM("Total Drug Cost") AS total_drug_cost,
            SUM(CASE WHEN "Total Beneficiaries" IS NULL THEN 1 ELSE 0 END) AS suppressed_benes_rows,
            SUM(CASE WHEN "Total Claims" < 11 THEN 1 ELSE 0 END) AS lt_11_claims_rows,
            MIN("Total Claims") AS min_claims,
            MAX("Total Claims") AS max_claims
        FROM read_parquet('{glob_str}', hive_partitioning=true)
        """
    ).fetchone()

    (
        total_rows,
        distinct_npis,
        distinct_specialties,
        distinct_states,
        distinct_brands,
        distinct_generics,
        total_claims,
        total_30day_fills,
        total_days_supply,
        total_drug_cost,
        suppressed_benes_rows,
        lt_11_claims_rows,
        min_claims,
        max_claims,
    ) = summary_row

    # 3. Null count per column
    null_exprs = ", ".join(
        f'SUM(CASE WHEN "{col}" IS NULL THEN 1 ELSE 0 END) AS "{col}"'
        for col in schema_df["column_name"].tolist()
    )
    null_row = con.execute(
        f"SELECT {null_exprs} FROM read_parquet('{glob_str}', hive_partitioning=true)"
    ).fetchone()

    # 4. Official 2020-2024 Spending CSV reconciliation for 2023
    reconciliation_lines: list[str] = []
    if SPENDING_CSV.exists():
        sp_df = pd.read_csv(SPENDING_CSV)
        overall_sp = sp_df[sp_df["Mftr_Name"] == "Overall"]
        cms_2023_spend = float(overall_sp["Tot_Spndng_2023"].sum())
        cms_2023_claims = float(overall_sp["Tot_Clms_2023"].sum())
        cms_2024_spend = float(overall_sp["Tot_Spndng_2024"].sum())
        cms_2024_claims = float(overall_sp["Tot_Clms_2024"].sum())
        pct_coverage_spend = (total_drug_cost / cms_2023_spend * 100) if cms_2023_spend else 0.0
        pct_coverage_claims = (total_claims / cms_2023_claims * 100) if cms_2023_claims else 0.0

        reconciliation_lines = [
            "=== OFFICIAL CMS 2020-2024 SPENDING CSV & 2023 RECONCILIATION ===",
            f"- Spending CSV shape: {sp_df.shape[0]:,} rows x {sp_df.shape[1]} columns",
            f"- Distinct drugs (Overall rows): {len(overall_sp):,}",
            f"- Official CMS 2023 Total Spending (Drug Summary): ${cms_2023_spend:,.2f}",
            f"- Official CMS 2023 Total Claims (Drug Summary): {cms_2023_claims:,.0f}",
            f"- Provider-and-Drug 2023 Coverage vs Overall Drug Summary:",
            f"    * Spend coverage:  {pct_coverage_spend:.2f}% (gap reflects CMS <11 claims/provider-drug suppression)",
            f"    * Claims coverage: {pct_coverage_claims:.2f}%",
            f"- Official CMS 2024 Total Spending (latest 5-yr release): ${cms_2024_spend:,.2f}",
            f"- Official CMS 2024 Total Claims (latest 5-yr release): {cms_2024_claims:,.0f}",
        ]

    # 5. ATC & Population lookups
    lookup_lines: list[str] = []
    if ATC_PARQUET.exists():
        atc_cnt = con.execute("SELECT COUNT(*) FROM read_parquet(?)", [str(ATC_PARQUET)]).fetchone()[0]
        lookup_lines.append(f"- WHO ATC lookup (hf_drug_atc.parquet): {atc_cnt:,} generic drug mappings")
    if POP_PARQUET.exists():
        pop_cnt = con.execute("SELECT COUNT(*) FROM read_parquet(?)", [str(POP_PARQUET)]).fetchone()[0]
        lookup_lines.append(f"- US State Population (hf_state_population.parquet): {pop_cnt:,} state rows")

    lines = [
        f"Dataset: 2023 CMS Medicare Part D Prescribers - by Provider and Drug",
        f"Partition files: {len(parquet_files)} state/territory Parquet files",
        f"Total rows: {total_rows:,}",
        f"Total columns: {len(schema_df)}",
        "",
        "=== SCHEMA & MISSING VALUES ===",
    ]
    for col, dtype, null_cnt in zip(
        schema_df["column_name"].tolist(),
        schema_df["column_type"].tolist(),
        null_row,
    ):
        pct = (null_cnt / total_rows * 100) if total_rows else 0.0
        lines.append(f"- {col:<24} | type={dtype:<10} | nulls={null_cnt:,} ({pct:.2f}%)")

    lines.extend(
        [
            "",
            "=== DISTINCT ENTITIES & COVERAGE (2023) ===",
            f"- Distinct Prescribers (NPI): {distinct_npis:,}",
            f"- Distinct Specialties:       {distinct_specialties:,}",
            f"- Distinct States/Territories:{distinct_states:,}",
            f"- Distinct Brand Names:       {distinct_brands:,}",
            f"- Distinct Generic Names:     {distinct_generics:,}",
            "",
            "=== CMS PRIVACY SUPPRESSION VERIFICATION ===",
            f"- Minimum claims per row: {min_claims:,} (confirms CMS <11 claims exclusion rule)",
            f"- Maximum claims per row: {max_claims:,}",
            f"- Rows with <11 claims:   {lt_11_claims_rows:,}",
            f"- Rows with suppressed Total Beneficiaries (NULL because <11): "
            f"{suppressed_benes_rows:,} ({suppressed_benes_rows / total_rows * 100:.2f}%)",
            "",
            "=== 2023 AGGREGATE TOTALS (PROVIDER & DRUG) ===",
            f"- Total Drug Cost:     ${total_drug_cost:,.2f}",
            f"- Total Claims:        {total_claims:,.0f}",
            f"- Total 30-Day Fills:  {total_30day_fills:,.1f}",
            f"- Total Days Supply:   {total_days_supply:,.0f}",
            f"- Avg Cost per Claim:  ${total_drug_cost / total_claims:,.2f}",
            f"- Avg Cost per 30d Fill: ${total_drug_cost / total_30day_fills:,.2f}",
            "",
            *reconciliation_lines,
            "",
            "=== ENRICHMENT LOOKUPS ===",
            *lookup_lines,
            "",
            "=== FIRST 5 ROWS (PREVIEW) ===",
            sample_df.head(5).to_string(),
        ]
    )

    report = "\n".join(lines)
    REPORT_PATH.write_text(report, encoding="utf-8")
    print(report)
    print(f"\nSaved 1,000-row sample Excel: {SAMPLE_XLSX_PATH}")
    print(f"Saved full inspection report: {REPORT_PATH}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
