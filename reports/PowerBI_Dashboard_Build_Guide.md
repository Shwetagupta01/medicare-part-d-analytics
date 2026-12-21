# Power BI Dashboard Build Guide (Star Schema + DAX)
## Medicare Part D Prescribing & Drug Spend Analytics (2020–2024)

This plain-English, step-by-step guide walks through loading the pre-built star-schema CSVs in `data/processed/powerbi_star_schema/` into **Microsoft Power BI Desktop**, configuring exact **1:Many** relationships, preventing **double-counting** on the 2020–2024 drug spending table, pasting verified **DAX measures**, and assembling a 4-page consulting-grade executive dashboard.

---

## 1. Star-Schema Inventory (`data/processed/powerbi_star_schema/`)

All 8 tables are pre-cleaned, typed (`DECIMAL(18,2)` reconciled to `$0.00` drift), and verified for 100% foreign-key referential integrity:

| File Name | Role | Rows | Grain (One Row Per...) | Key Join Columns |
| :--- | :---: | :---: | :--- | :--- |
| `dim_drug_atc.csv` | **Dimension** | `2,064` | Unique normalized generic molecule (`generic_name_key`) with WHO ATC hierarchy | `generic_name_key` (PK) |
| `dim_state.csv` | **Dimension** | `62` | CMS state, DC, territory, military, or foreign code (`state_code`) + Census pop | `state_code` (PK) |
| `fact_2023_specialty_kpi.csv` | **Dimension / Fact** | `174` | Unique 2023 prescribing specialty (`specialty`) with pre-aggregated KPIs | `specialty` (PK) |
| `fact_2023_drug_summary.csv` | **Fact** | `3,144` | 2023 Brand + Generic pair across all prescribers | `generic_name_key` (FK) |
| `fact_drug_spending_2020_2024.csv` | **Fact** | `61,405` | Drug × Manufacturer (`Overall` or labeler) × Year (2020–2024) | `generic_name_key` (FK), `year`, `is_overall` |
| `fact_2023_state_kpi.csv` | **Fact** | `62` | 2023 State / territory partition rollup | `state_code` (FK) |
| `fact_2023_specialty_drug_top.csv` | **Fact** | `668` | Top drugs inside major 2023 prescribing specialties | `specialty` (FK), `generic_name_key` (FK) |
| `fact_2023_top_prescribers.csv` | **Fact** | `18,459` | Top 10K spend & Top 10K claims NPIs (union) for HCP targeting | `state_code` (FK), `specialty` (FK) |

> [!WARNING]
> **NEVER sum `fact_drug_spending_2020_2024` unfiltered!** Every drug has **both** an `is_overall = TRUE` aggregate row **and** individual manufacturer rows (`is_overall = FALSE`). Summing all `61,405` rows without filtering double-counts every dollar and claim. Always enforce `is_overall = TRUE` for macro/drug visuals and `is_overall = FALSE` exclusively on Manufacturer Benchmark visuals.

---

## 2. Step-by-Step Load & Data Prep in Power BI Desktop

1. **Import CSVs:** Open Power BI Desktop → **Get Data → Text/CSV** → import all 8 files from `data/processed/powerbi_star_schema/`. Click **Transform Data** to open Power Query Editor.
2. **Verify Data Types in Power Query:**
   * Ensure `year` in `fact_drug_spending_2020_2024` is **Whole Number (`Int64`)**.
   * Ensure `is_overall`, `is_50_states_plus_dc`, `atc_matched_flag`, `multiple_routes`, `is_bene_suppressed` are **True/False (Boolean)**.
   * Ensure dollar columns (`total_drug_cost`, `total_spending_usd`, `avg_cost_per_30day_fill`) are **Decimal Number** or **Fixed Decimal Number (`Currency`)**.
   * Ensure `prescriber_npi` in `fact_2023_top_prescribers` is **Text** (so NPIs never format with commas or lose leading zeros).
   * Confirm the first row is promoted as headers (**Use First Row as Headers**) on every table.
3. **Create a Calendar Year Dimension Table (Recommended for Clean YoY DAX):**
   * In Power BI **Modeling → New Table**, paste:
     ```dax
     dim_year =
     SELECTCOLUMNS(
         GENERATESERIES(2020, 2024, 1),
         "Year", [Value],
         "Year Label", FORMAT([Value], "0")
     )
     ```
   * Mark `dim_year[Year]` as **Whole Number** and sort `[Year Label]` by `[Year]`.
4. **Click Close & Apply** to load tables into the model.

---

## 3. Exact Star-Schema Relationships (Model View)

Open **Model View** in Power BI Desktop and configure these **Single-Direction (`1` → `*`)** relationships (turn **OFF** bi-directional cross-filtering to avoid ambiguity):

| From Table (Many `*` / Fact) | Column | Cardinality | Cross-Filter | To Table (One `1` / Dim) | Column | Active? |
| :--- | :--- | :---: | :---: | :--- | :--- | :---: |
| `fact_2023_drug_summary` | `generic_name_key` | `* : 1` | Single (`dim` → `fact`) | `dim_drug_atc` | `generic_name_key` | **Active** |
| `fact_drug_spending_2020_2024` | `generic_name_key` | `* : 1` | Single (`dim` → `fact`) | `dim_drug_atc` | `generic_name_key` | **Active** |
| `fact_drug_spending_2020_2024` | `year` | `* : 1` | Single (`dim` → `fact`) | `dim_year` | `Year` | **Active** |
| `fact_2023_specialty_drug_top` | `generic_name_key` | `* : 1` | Single (`dim` → `fact`) | `dim_drug_atc` | `generic_name_key` | **Active** |
| `fact_2023_specialty_drug_top` | `specialty` | `* : 1` | Single (`dim` → `fact`) | `fact_2023_specialty_kpi` | `specialty` | **Active** |
| `fact_2023_state_kpi` | `state_code` | `1 : 1` (or `* : 1`) | Single (`dim_state` → `fact`) | `dim_state` | `state_code` | **Active** |
| `fact_2023_top_prescribers` | `state_code` | `* : 1` | Single (`dim` → `fact`) | `dim_state` | `state_code` | **Active** |
| `fact_2023_top_prescribers` | `specialty` | `* : 1` | Single (`dim` → `fact`) | `fact_2023_specialty_kpi` | `specialty` | **Active** |

### Default Model / Filter Guardrails (Set Immediately!)
1. **Prevent 2020–2024 Double-Counting:** Drag `fact_drug_spending_2020_2024[is_overall]` into **Filters on all pages** (or onto Pages 1 & 2) and select **`True`** — *and* also embed `is_overall = TRUE()` inside your DAX measures (below) as a double safety lock. On Page 4 (Manufacturer Benchmarks), set a visual/page-level filter `is_overall = False`.
2. **Default 50 States + DC Filter for State Per-Capita Visuals:** On Page 3 state per-capita rankings, filter `dim_state[is_50_states_plus_dc] = True` so Territories/Military (`AA/AE/AP`) with missing Census populations do not distort rankings.

---

## 4. Copy-Paste DAX Measures Library

Create a dedicated measures table (**Home → Enter Data → name `_Measures`**, then hide dummy `Column1` after adding measures):

### A. 2023 Provider-and-Drug Core Measures (`fact_2023_drug_summary` & `fact_2023_state_kpi`)

```dax
// 1. Total 2023 Gross Spend (Provider-Reported, $212.69B across 3,144 drug pairs)
Total Spend =
SUM ( fact_2023_drug_summary[total_drug_cost] )
```

```dax
// 2. Total 2023 Prescription Claims (1.39B claims)
Total Claims =
SUM ( fact_2023_drug_summary[total_claims] )
```

```dax
// 3. Total 2023 Standardized 30-Day Fills (2.57B fills)
Total 30-Day Fills =
SUM ( fact_2023_drug_summary[total_30day_fills] )
```

```dax
// 4. Weighted Avg Cost per 30-Day Fill ($82.73 overall; Brand $793.62 vs Generic $14.13)
Cost per 30-Day Fill =
DIVIDE (
    [Total Spend],
    [Total 30-Day Fills],
    BLANK ()
)
```

```dax
// 5. Weighted Avg Cost per Claim ($152.62 overall)
Cost per Claim =
DIVIDE (
    [Total Spend],
    [Total Claims],
    BLANK ()
)
```

```dax
// 6. Brand Spend Share % (84.25% overall in 2023)
Brand Spend Share % =
DIVIDE (
    CALCULATE (
        [Total Spend],
        fact_2023_drug_summary[brand_generic_proxy] = "Brand"
    ),
    [Total Spend],
    BLANK ()
)
```

```dax
// 7. Generic Claims Share % (88.69% overall in 2023)
Generic Claims Share % =
DIVIDE (
    CALCULATE (
        [Total Claims],
        fact_2023_drug_summary[brand_generic_proxy] = "Generic"
    ),
    [Total Claims],
    BLANK ()
)
```

### B. 2020–2024 Macro Trend Measures (Double-Counting Safe via `is_overall = TRUE()`)

```dax
// 8. Official CMS Macro Spending (2020–2024, strictly is_overall = TRUE)
Macro Overall Spend (2020-2024) =
CALCULATE (
    SUM ( fact_drug_spending_2020_2024[total_spending_usd] ),
    fact_drug_spending_2020_2024[is_overall] = TRUE ()
)
```

```dax
// 9. Official CMS Macro Claims (2020–2024, strictly is_overall = TRUE)
Macro Overall Claims (2020-2024) =
CALCULATE (
    SUM ( fact_drug_spending_2020_2024[total_claims] ),
    fact_drug_spending_2020_2024[is_overall] = TRUE ()
)
```

```dax
// 10. YoY Spend Growth % (Requires dim_year[Year] on visual axis or slicer)
YoY Spend Growth % =
VAR CurrentYear = SELECTEDVALUE ( dim_year[Year] )
VAR CurrentSpend = [Macro Overall Spend (2020-2024)]
VAR PriorSpend =
    CALCULATE (
        [Macro Overall Spend (2020-2024)],
        REMOVEFILTERS ( dim_year ),
        dim_year[Year] = CurrentYear - 1
    )
RETURN
IF (
    NOT ISBLANK ( CurrentYear ) && NOT ISBLANK ( PriorSpend ) && PriorSpend > 0,
    DIVIDE ( CurrentSpend - PriorSpend, PriorSpend ),
    BLANK ()
)
```

### C. State Per-Capita & Manufacturer Benchmark Measures

```dax
// 11. State Spend per Census Resident (uses fact_2023_state_kpi; filter is_50_states_plus_dc = TRUE)
State Spend per Capita =
DIVIDE (
    SUM ( fact_2023_state_kpi[total_drug_cost] ),
    SUM ( fact_2023_state_kpi[population_2023] ),
    BLANK ()
)
```

```dax
// 12. Manufacturer Spend (strictly is_overall = FALSE for labeler benchmarking)
Manufacturer Labeler Spend =
CALCULATE (
    SUM ( fact_drug_spending_2020_2024[total_spending_usd] ),
    fact_drug_spending_2020_2024[is_overall] = FALSE ()
)
```

> [!TIP]
> **Formatting:** Format `[Total Spend]`, `[Macro Overall Spend (2020-2024)]`, `[Cost per 30-Day Fill]`, `[State Spend per Capita]`, and `[Manufacturer Labeler Spend]` as **Currency (`$#,##0.00` or `$#,##0`)**; format `[Brand Spend Share %]`, `[Generic Claims Share %]`, and `[YoY Spend Growth %]` as **Percentage (`0.00%`)**; and format `[Total Claims]` as **Whole Number (`#,##0`)**.

---

## 5. Recommended 4-Page Executive Dashboard Layout

### Page 1: Executive Overview & 5-Year Macro Trajectory
* **Top KPI Cards (5 cards):** `Macro Overall Spend (2020-2024)` (filtered to 2024 = `$288.67B`), `YoY Spend Growth %` (`+4.66%` in 2024), `Total Spend` (`$212.69B` 2023 provider-reported), `Brand Spend Share %` (`84.25%`), `Cost per 30-Day Fill` (`$82.73`).
* **Left Visual (Combo Line & Column Chart):** `dim_year[Year]` vs. `[Macro Overall Spend (2020-2024)]` (bars) & `[YoY Spend Growth %]` (line).
* **Right-Top Visual (100% Stacked Bar):** `fact_2023_drug_summary[brand_generic_proxy]` across `[Total Spend]` (`84.25%` Brand) vs. `[Total Claims]` (`88.69%` Generic).
* **Right-Bottom Visual (Multi-Line Chart):** Top 6 growth drugs (*Eliquis, Ozempic, Jardiance, Mounjaro, Trulicity, Farxiga*) over `dim_year[Year]`.
* **Slicers:** `dim_drug_atc[atc_level_1_label]`, `fact_2023_drug_summary[brand_generic_proxy]`.

### Page 2: Therapeutic Architecture & Product Portfolio
* **Left Visual (Clustered Bar Chart):** `dim_drug_atc[atc_level_1_label]` showing `[Total Spend]` vs. `[Total Claims]` + Tooltips showing `[Cost per 30-Day Fill]`.
* **Right Visual (Scatter / Quadrant Plot):** `fact_2023_drug_summary[brand_name]` with X = `[Total 30-Day Fills]` (log scale), Y = `[Cost per 30-Day Fill]` (log scale), Bubble Size = `[Total Spend]`, Legend = `brand_generic_proxy`.
* **Bottom Table (Drill-Down Matrix):** `brand_name`, `generic_name`, `atc_level_2_label`, `distinct_prescribers`, `[Total Claims]`, `[Total 30-Day Fills]`, `[Total Spend]`, `[Cost per 30-Day Fill]` — *never include `reported_bene_sum_partial` as unique patients!*

### Page 3: Geography & Prescribing Specialty Economics
* **Left Visual (Filled US Map + Bar):** `dim_state[state_code]` (filtered `is_50_states_plus_dc = TRUE`) shaded by `[State Spend per Capita]` (`NY $897.79`, `KY $854.45`) alongside Top 10 states by `fact_2023_state_kpi[total_drug_cost]` (`CA $20.90B`). Add explicit footnote banner noting Census resident population denominator.
* **Right-Top Visual (Bar + Lollipop/Table):** Top 15 specialties from `fact_2023_specialty_kpi[specialty]` ordered by `total_drug_cost`, displaying `avg_cost_per_30day_fill` (`Hem-Onc $1,444.42` vs. `FP $41.31`) and `brand_share_pct`.
* **Right-Bottom Visual (Interactive Cross-Filter Table):** `fact_2023_specialty_drug_top` showing Top 3 drugs per specialty (`pct_of_specialty_cost`) and Top-10K HCP preview from `fact_2023_top_prescribers` (`top_segment_group`, `spend_rank`, `city`).

### Page 4: Manufacturer Competition & Price Inflation Audit
* **Page Filter:** `fact_drug_spending_2020_2024[is_overall] = FALSE` (for Labeler Panel) / `is_overall = TRUE` (for Competition Tier Panel).
* **Left Visual:** Manufacturer count competition buckets (`1 Mftr` Single-Source vs. `10+ Mftrs` Commodity Generic) comparing `[Macro Overall Spend (2020-2024)]` vs. `[Macro Overall Claims (2020-2024)]`.
* **Right Visual:** Labeler comparison using `fact_drug_spending_2020_2024[manufacturer_clean]` (grouped into Global Innovators vs. Indian Generics like Aurobindo, Dr. Reddy's, Zydus, Lupin, Cipla) comparing `[Manufacturer Labeler Spend]` vs. claim volume, with `outlier_flag` & `multiple_routes` data quality slicer.
