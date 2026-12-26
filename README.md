# US Medicare Part D Prescribing & Drug Spend Analysis (2020 to 2024)

[![Python](https://img.shields.io/badge/Python-3.11%2B-blue.svg)](https://www.python.org/)
[![DuckDB](https://img.shields.io/badge/DuckDB-SQL-FFF000.svg)](https://duckdb.org/)
[![SQLite](https://img.shields.io/badge/SQLite-Database-003B57.svg)](https://www.sqlite.org/)
[![Power BI](https://img.shields.io/badge/Power%20BI-Star%20Schema-F2C811.svg)](https://powerbi.microsoft.com/)
[![Excel](https://img.shields.io/badge/MS%20Excel-Workbook-217346.svg)](#)

This project analyzes **26,794,878 prescriber-level records** (`1,104,162` prescribers, `$212.69B` in drug spend) from the **2023 CMS Medicare Part D Prescribers** dataset along with **5-year drug spending data (2020 to 2024, `$288.67B` in 2024)**. Using Python, DuckDB, SQLite, SQL, Excel, and Power BI, I built a clean data pipeline to answer practical questions about US prescription drug spending, brand vs. generic costs, therapeutic categories, state trends, and prescribing specialties.

---

## Project Goals & Questions Answered

Medicare Part D is the largest public outpatient prescription drug program in the US, crossing **$288.67 billion** in gross drug spending across **1.71 billion** claims in 2024. Working with raw CMS files involves a few real data challenges: large file sizes (`26.79M` rows), `Overall` summary rows mixed with manufacturer rows (which can cause double counting), suppressed counts for drugs with fewer than 11 claims or patients, and drugs that belong to different therapeutic classes depending on how they are taken (oral vs. topical or eye drops).

In this project, I built a memory-safe workflow (`DuckDB` + `SQLite` + `Python` + `Power BI` + `Excel`) to answer five main questions:
1. **Brand vs. Generic Costs:** How much of total spending and prescription volume comes from branded drugs compared to generics?
2. **5-Year Growth Trends:** Which drugs drove the **+$94.58B (+48.73%)** growth from 2020 to 2024, especially in diabetes and weight-loss drugs (GLP-1s)?
3. **Therapeutic Categories (WHO ATC):** Which medical categories have the highest cost per prescription once drugs are mapped properly by route of administration?
4. **States & Prescribing Specialties:** How do primary care providers (`Internal Medicine, Nurse Practitioner, Family Practice`) compare with specialists (`Hematology-Oncology, Rheumatology`), and how do state totals compare with per-person spending?
5. **Global Innovators vs. Indian Generic Suppliers:** What share of US Medicare prescriptions is supplied by Indian generic companies (`Aurobindo, Dr. Reddy's, Zydus, Lupin, Cipla`, etc.) compared to global brand manufacturers?

---

## Key Summary Numbers

| Metric | Result | Notes |
| :--- | :---: | :--- |
| **2024 Official Gross Spend** | **$288.67B** (`1,711.66M` claims) | `is_overall = TRUE` across `3,625` drugs; up **+48.73% (+$94.58B, 10.43% CAGR)** from 2020 (`$194.09B`). |
| **2023 Provider Dataset Spend** | **$212.69B** (`1,393.57M` claims) | Covers **77.11%** of official 2023 spend (`$275.81B`) and **86.20%** of claims (due to CMS `<11` claim privacy filtering). |
| **2023 Dataset Size** | **1,104,162 Prescribers** / **3,144 Drug Pairs** | `26,794,878` rows across `174` specialties, `62` state/territory codes, and `1,779` generic molecules. |
| **Brand vs. Generic Split (2023)** | **84.25%** spend vs. **88.69%** claims | Brands average **$793.62** per 30-day fill vs. **$14.13** for generics (**56x gap**). `185` medical supplies/devices separated (`0.23%`). |
| **Top Drug Concentration (2023)** | **Top 250 = 85.46%** of spend | Top 10 drugs (`0.32%`) make up **30.39%** (`$64.64B`); Top 100 (`3.18%`) make up **69.61%** (`$148.06B`). |
| **WHO ATC Mapping Coverage** | **99.94%** of drug spend | Mapped via RxNav WHO ATC plus `81` generic and `26` brand-route manual fixes (`99.72%` of total spend). |
| **Oncology (`L`) vs. Cardio (`C`)** | **$2,392.73** vs. **$14.90** per 30-day fill | **160.6x gap:** Cancer/immune drugs (`L`) take `21.22%` of spend on `0.84%` of claims; Heart drugs (`C`) take `31.39%` of claims. |
| **Indian Generic Share (2024)** | **34.36% of all US claims** (`588.16M`) | `12` Indian generic labelers collect **$12.18B (`4.22%`)** at **$20.70/claim** vs. **$1,201.83/claim** for global innovators (`58x`). |
| **CMS `<11` Patient Privacy** | **14,757,509 rows (`55.08%`)** | Kept strictly as `NULL` (never replaced with `0` or summed as unique patient counts). |

---

## Project Workflow

```mermaid
flowchart LR
    RAW["CMS Public Data: 2023 Prescribers (62 Parquet files, 26.79M rows) & 2020-2024 Spending CSV + RxNav ATC + Census Pop"] --> DUCK["DuckDB Database (3GB RAM limit, exact DECIMAL 18,2, product & ATC cleanup)"]
    DUCK --> SQL["20 SQL Queries (Trends, Pareto, CAGR, State & Specialty Analysis)"]
    DUCK --> SQLITE["SQLite Summary DB (14 Tables)"]
    DUCK --> PBI["Power BI Star Schema (8 CSVs + DAX)"]
    SQL --> VIZ["Python Charts (6 PNGs at 300 DPI)"]
    SQL --> XLSX["7-Tab Excel Workbook (1,307 Formulas)"]
    VIZ --> BRIEF["Final Report & PowerPoint Deck"]
    XLSX --> BRIEF
```

---

## Charts & Key Findings

### 1. Brand vs. Generic Spend and Top 10 Drugs (2023)
Branded drugs account for only **10.96% of claims** (`152.78M`) but drive **84.25% of total spend (`$179.20B`)** at **$793.62 per 30-day fill**, led by *Eliquis* (`$17.39B`), *Ozempic* (`$8.54B`), and *Jardiance* (`$8.03B`). On the other hand, all Top 10 high-volume drugs are generics, led by *Atorvastatin* (`67.6M` claims, `$5.95/fill`) and *Amlodipine* (`46.6M`, `$3.58/fill`).
![Brand vs Generic Spend and Volume](visualizations/01_spend_vs_volume_brand_generic_2023.png)

### 2. Five-Year Drug Spend & GLP-1 Growth (2020 to 2024)
Official Part D gross spend (`is_overall = TRUE`) grew **+48.73% (`$194.1B` to `$288.7B`)** between 2020 and 2024, slowing to `+4.66%` YoY in 2024. Growth was led by *Ozempic* (`$1.46B` to `$12.97B`), *Eliquis* (`$9.94B` to `$20.77B`), *Jardiance* (`$2.38B` to `$11.44B`), *Mounjaro* (`$0` to `$6.34B`), and *Farxiga* (`$0.74B` to `$5.29B`), while *Trulicity* peaked in 2023 (`$7.36B`) and dropped to `$5.45B` in 2024 as prescribers shifted to newer drugs.
![Five Year Spend and GLP-1 Surge](visualizations/02_five_year_spend_and_glp1_surge_2020_2024.png)

### 3. Drug Spending by WHO ATC Category (2023)
After mapping drugs to WHO ATC classes (`99.94%` drug spend coverage), there is a **160.6x gap in cost per 30-day fill** between Oncology/Immunology (`L`: `21.22%` of spend on `0.84%` of claims at **`$2,392.73/fill`**) and Cardiovascular (`C`: `31.39%` of all claims on `7.20%` of spend at **`$14.90/fill`**). Alimentary/Metabolism (`A`, which includes diabetes drugs) ranks #1 in total spend (`26.32%`, `$55.99B`).
![WHO ATC Therapeutic Architecture](visualizations/03_who_atc_therapeutic_architecture_2023.png)

### 4. State Total Spend vs. Per-Person Spend (50 States + DC, 2023)
Looking at the **50 US States + DC (`$210.17B`, `98.81%`)**, the 10 largest states account for **55.44%** of all spending, led by **California (`$20.90B`)**, **New York (`$17.57B`)**, **Florida (`$15.60B`)**, and **Texas (`$14.87B`)**. Per resident, however, **New York (`$897.79`), Kentucky (`$854.45`), Connecticut (`$844.35`), West Virginia (`$814.71`), and Alabama (`$806.86`)** rank highest, while California is `#34` (`$536.48`) and Texas is `#39` (`$487.63`) *(calculated using 2023 US Census total population)*.
![State Per Capita vs Total Spend](visualizations/04_state_per_capita_vs_total_spend_2023.png)

### 5. Prescribing Specialty Breakdown (2023)
The Top 15 specialties account for **89.5% (`$190.41B`)** of provider spend. Primary care (`Internal Medicine $33.99B`, `Nurse Practitioner $32.98B`, `Family Practice $29.50B`) drives **45.4% of spend and 65.8% of claims** at `$41` to `$82` per fill. In contrast, **Hematology-Oncology (`$18.08B` at `$1,444.42/fill`)**, **Infectious Disease (`$818.88/fill`)**, and **Rheumatology (`$421.61/fill`, `95.5%` brand)** have much higher per-prescription costs.
![Specialty Prescribing Economics](visualizations/05_specialty_prescribing_economics_2023.png)

### 6. Top Drug Concentration & Spend Quadrants (2023)
Out of `3,144` drug pairs, the **Top 10 drugs drive 30.39% of spend**, **Top 100 drive 69.61%**, and **Top 250 drive 85.46%**. Among `944` major drugs (`>=$10M` spend, `98.6%` of total), **403 specialty drugs** make up **24.90% of spend on just 0.63% of claims** (`$8,031` median fill).
![Pareto and Specialty Quadrant](visualizations/06_pareto_and_specialty_quadrant_2023.png)

---

## Repository Structure

```plaintext
medicare-part-d-analytics/
├── data/
│   ├── raw/                                               # Large raw CMS CSV, Parquet files & PDFs (gitignored)
│   │   └── CMS_SPENDING_PROVENANCE.md                     # Official SHA-256 checksums and CMS source details
│   └── processed/
│       ├── powerbi_star_schema/                           # 8 cleaned CSV tables (3 dimension + 5 fact tables)
│       ├── sql_outputs/                                   # 20 exported CSV results (q01 to q20)
│       └── Medicare_Part_D_Executive_Workbook.xlsx        # 7-tab Excel workbook with 1,307 live formulas
├── scripts/
│   ├── 00_acquire_cms_mirrors.py                          # Downloads CMS Spending CSV/PDFs, ATC & 2023 Parquet files
│   ├── 01_inspect_raw_data.py                             # Checks raw file schemas, nulls & CMS totals using DuckDB
│   ├── 02_build_clean_warehouse.py                        # Builds DuckDB, SQLite & Power BI CSVs with ATC fixes
│   ├── 03_run_sql_analytics.py                            # Runs all 20 SQL queries and saves CSV outputs
│   ├── 04_generate_visualizations_and_workbook.py         # Creates 6 PNG charts & 7-tab Excel workbook
│   └── 05_generate_presentation_and_pbi_assets.py         # Creates 9-slide PowerPoint deck & Power BI theme/DAX
├── sql/
│   ├── 01_core_kpis.sql                                   # q01-q05: Summary KPIs, 5-yr trend, suppression, ATC audit
│   ├── 02_drug_and_atc_analysis.sql                       # q06-q10: Spend vs volume, ATC L1/L2, competition, Indian Pharma
│   ├── 03_geography_and_specialty.sql                     # q11-q15: State per-capita, regions, specialty breakdown
│   └── 04_high_cost_outliers_and_growth.sql               # q16-q20: Pareto curve, GLP-1 growth, price CAGR, outliers
├── powerbi/
│   ├── Medicare_Part_D_Analytics.pbix                     # Interactive 4-page Power BI Desktop dashboard
│   ├── medicare_consulting_theme.json                     # Power BI color theme file
│   └── dax_measures_copy_paste.dax                        # DAX measures for the Power BI model
├── visualizations/                                        # 6 PNG charts (300 DPI)
├── reports/
│   ├── Medicare_Part_D_Executive_Consulting_Brief.md      # Written summary report with insights & limitations
│   ├── Medicare_Part_D_Executive_Consulting_Deck.pdf      # PDF version of the 9-slide presentation
│   └── Medicare_Part_D_Executive_Consulting_Deck.pptx     # Editable 9-slide PowerPoint presentation
├── requirements.txt
├── .gitignore
└── README.md
```

---

## Data Cleaning & Accuracy Checks

1. **Memory-Safe Processing (`DuckDB` + `SQLite`):** Processed `26,794,878` Parquet rows (`338 MB`) within a `3 GB` RAM limit using `DECIMAL(18,2)` so monetary totals match with `$0.00` rounding drift across DuckDB, SQLite, and Power BI CSVs.
2. **Avoiding Double Counting (`is_overall = TRUE` vs. `FALSE`):** Used `is_overall = TRUE` rows for 2020 to 2024 drug and macro totals (`q02, q09, q17, q18, q20`), and `is_overall = FALSE` rows only when comparing individual manufacturers (`q10`).
3. **CMS `<11` Privacy Rules:** Kept `14,757,509` suppressed 2023 patient counts (`55.08%`) and `2,000` 5-year drug rows as `NULL` instead of `0`, and avoided summing partial patient counts across prescribers.
4. **Pharmacy & Route Fixes:** Added `81` generic molecule overrides and `26` brand-route fixes (for example, separating topical *Opzelura* `D11AH` from oral *Jakafi* `L01EJ`, and eye-drop *Restasis* `S01XA` from systemic *Cyclosporine* `L04AD`), plus separated `185` medical devices/supplies from drugs.
5. **Outlier & Denominator Notes:** Flagged `395` CMS `outlier_flag = 1` drugs, `191` multi-route (`*`) drugs, and EUA-to-commercial price jumps like *Lagevrio (Eua)* in `q18`, and noted that state per-capita rates use total US Census population (`q11`).

---

## How to Run Locally

### Requirements
* Python **3.11+**
* About **1.5 GB** of free disk space for raw Parquet files and databases

### Steps
```bash
# 1. Clone the repository
git clone https://github.com/Shwetagupta01/medicare-part-d-analytics.git
cd medicare-part-d-analytics

# 2. Install Python packages
pip install -r requirements.txt

# 3. Download CMS 2020-2024 Spending CSV, 2023 Prescriber Parquets & ATC/Census lookups
python scripts/00_acquire_cms_mirrors.py

# 4. Inspect raw schemas and CMS totals
python scripts/01_inspect_raw_data.py

# 5. Build DuckDB warehouse, SQLite summary DB & 8 Power BI Star Schema CSVs
python scripts/02_build_clean_warehouse.py

# 6. Run all 20 SQL queries and export CSV results
python scripts/03_run_sql_analytics.py

# 7. Generate all 6 PNG charts & the 7-tab Excel workbook
python scripts/04_generate_visualizations_and_workbook.py

# 8. Generate the 9-slide PowerPoint deck & Power BI assets
python scripts/05_generate_presentation_and_pbi_assets.py
```

---

## Author

**Shweta Gupta**  
*B.Pharm Student | Healthcare Data Analyst*  
* Veterinary Medicine Research & Development Internee, Zoetis (Formerly Pfizer Animal Health)  
* Published Author (*STM Journals*)  
* Certified in Good Clinical Practice (NIDA CTN) & Advanced MS Excel  

LinkedIn: https://www.linkedin.com/in/guptashweta01/
