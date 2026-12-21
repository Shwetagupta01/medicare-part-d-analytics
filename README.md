# 💊 US Medicare Part D Prescribing & Drug Spend Analytics (2020–2024)

[![Python](https://img.shields.io/badge/Python-3.11%2B-blue.svg)](https://www.python.org/)
[![DuckDB](https://img.shields.io/badge/DuckDB-Out--of--Core%20SQL-FFF000.svg)](https://duckdb.org/)
[![SQLite](https://img.shields.io/badge/SQLite-Summary%20Warehouse-003B57.svg)](https://www.sqlite.org/)
[![Power BI](https://img.shields.io/badge/Power%20BI-Star%20Schema%20%2B%20DAX-F2C811.svg)](https://powerbi.microsoft.com/)
[![Excel](https://img.shields.io/badge/MS%20Excel-Multi--Tab%20Workbook-217346.svg)](#)
[![Domain](https://img.shields.io/badge/Domain-Healthcare%20%7C%20Market%20Access%20%7C%20Pharma-orange.svg)](#)

> **Independent Healthcare Analytics Capstone Project (Official CMS Public Use Data):** An end-to-end analytical data warehouse, SQL analytics suite, Power BI star schema, executive Excel workbook, and market-access strategy report analyzing **26,794,878 prescriber-drug records (1,104,162 NPIs; $212.69B)** from **2023 CMS Medicare Part D Prescribers** alongside **5-year longitudinal drug spending (2020–2024; $288.67B in 2024)**. Designed to bridge clinical pharmacy expertise (WHO ATC overrides, salt/formulation normalization) with scalable out-of-core analytics for life-sciences commercial and payer strategy.

---

## 🌟 Research Background & Business Context

Medicare Part D represents the single largest public outpatient prescription drug program in the United States, surpassing **$288.67 billion** in gross annual drug spending in 2024 across **1.71 billion** claims. Yet raw CMS public datasets pose formidable engineering and domain challenges: multi-gigabyte row volumes (`26.79M` rows), `Overall` vs. manufacturer double-counting traps, `<11`-claim privacy suppression, supply-duration distortion across acute vs. chronic fills, and route-dependent drug classifications.

This project implements a reproducible, RAM-safe pipeline (`DuckDB` + `SQLite` + `Python` + `Power BI` + `Excel`) answering high-stakes commercial and market-access questions:
* **Product Economics:** How starkly do branded drugs vs. multi-source generics split spend and prescription volume?
* **Longitudinal Growth & GLP-1 Disruption:** Which therapies drove the **+$94.58B (+48.73%)** five-year Part D expansion, and how are GLP-1/GIP therapies cannibalizing incumbents?
* **Therapeutic Architecture (WHO ATC):** Where are cost-per-fill disparities concentrated once topical/ophthalmic vs. systemic routes are properly disambiguated?
* **Prescriber & Geographic Targeting:** How do Primary Care & APPs (`IM, NP, FP, PA`) compare with high-cost subspecialties (`Hem-Onc, Rheumatology`), and why do per-capita state leaders diverge from total-spend states?
* **Global Innovators vs. Indian Generics:** What share of US Medicare prescriptions is supplied by Indian generic labelers (`Aurobindo, Dr. Reddy's, Zydus, Lupin, Cipla`, etc.) versus global biopharma innovators?

---

## 📈 Verified Executive KPI Summary

| Strategic Market Metric | Verified Value | Analytical Scope & Commercial Takeaway |
| :--- | :---: | :--- |
| **Official 2024 CMS Gross Spend** | **$288.67B** (`1,711.66M` claims) | `is_overall = TRUE` across `3,625` drugs; **+48.73% (+$94.58B, 10.43% CAGR)** from 2020 (`$194.09B`). |
| **2023 Provider-Reported Spend** | **$212.69B** (`1,393.57M` claims) | Covers **77.11%** of official 2023 CMS spend (`$275.81B`) & **86.20%** of claims due to `<11`-claim rule. |
| **Prescribers, Drugs & Partitions (2023)** | **1,104,162 NPIs** · **3,144 Drug Pairs** | `26,794,878` rows across `174` specialties, `62` state/territory partitions, and `1,779` generic molecules. |
| **Brand vs. Generic Asymmetry (2023)** | **84.25%** spend vs. **88.69%** claims | Brands cost **$793.62 / 30d fill** vs. Generics at **$14.13** weighted avg (**56x gap**); `185` Devices isolated (`0.23%`). |
| **Pareto Drug Concentration (2023)** | **Top 250 = 85.46%** of spend | Top 10 drugs (`0.32%`) capture **30.39%** (`$64.64B`); Top 100 (`3.18%`) capture **69.61%** (`$148.06B`). |
| **WHO ATC Enrichment Coverage** | **99.94%** non-device drug spend | RxNav WHO ATC + `81` generic & `26` brand-route clinical overrides (`99.72%` of all spend, `99.59%` claims). |
| **ATC Cost-per-Fill Split (`L` vs. `C`)** | **$2,392.73** vs. **$14.90 / 30d fill** | **160.6x gap:** Oncology/Immuno (`L`) drives `21.22%` spend on `0.84%` claims; Cardio (`C`) drives `31.39%` claims. |
| **Indian Generic Supply Share (2024)** | **34.36% of ALL US claims** (`588.16M`) | `12` Indian generic labelers collect just **$12.18B (`4.22%`)** at **$20.70/claim** vs. **$1,201.83/claim** for Innovators (`58x`). |
| **CMS `<11`-Beneficiary Suppression** | **14,757,509 rows (`55.08%`)** | Strictly preserved as `NULL` (zero `0`-imputation; never summed across prescribers as unique patient counts). |

---

## 🏗️ Data Architecture & Analytics Pipeline

```mermaid
flowchart LR
    RAW["CMS Public Mirrors: 2023 Prescribers (62 Parquet, 26.79M rows) & 2020-2024 Spending CSV + RxNav ATC + Census Pop"] --> DUCK["DuckDB Warehouse (Out-of-Core 3GB RAM, DECIMAL 18,2, 3-Way Classifier & 107 ATC Overrides)"]
    DUCK --> SQL["20 Analytical SQL Queries (CTEs, Window Functions, Pareto, CAGR, Anomaly Isolation)"]
    DUCK --> SQLITE["SQLite Summary DB (14 Tables, Verified $0.00 Drift)"]
    DUCK --> PBI["Power BI Star Schema (8 CSVs + DAX Measures)"]
    SQL --> VIZ["Python Matplotlib/Seaborn (6 x 300 DPI Charts)"]
    SQL --> XLSX["7-Tab Executive Excel Workbook (1,307 Live Formulas)"]
    VIZ --> BRIEF["Consulting Brief, Power BI Guide & Interview Q&A"]
    XLSX --> BRIEF
```

---

## 🖼️ Visual Intelligence Gallery (300 DPI)

### 1. Brand vs. Generic Cost Asymmetry & Top 10 Leaders (2023)
Branded drugs account for only **10.96% of claims** yet drive **84.25% of gross spend (`$179.20B`)** at **$793.62 / 30-day fill**, led by *Eliquis* (`$17.39B`), *Ozempic* (`$8.54B`), and *Jardiance* (`$8.03B`). Meanwhile, all Top 10 Volume Workhorses are generics led by *Atorvastatin* (`67.6M` claims, `$5.95/fill`) and *Amlodipine* (`46.6M`, `$3.58/fill`).
![Brand vs Generic Spend and Volume](visualizations/01_spend_vs_volume_brand_generic_2023.png)

### 2. Five-Year Macro Spend & GLP-1 / Cardiometabolic Surge (2020–2024)
Official Part D gross spend (`is_overall = TRUE`) grew **+48.73% (`$194.1B → $288.7B`)** from 2020–2024 before moderating to `+4.66%` YoY in 2024. Cardiometabolic leaders *Ozempic* (`$1.46B → $12.97B`), *Eliquis* (`$9.94B → $20.77B`), *Jardiance* (`$2.38B → $11.44B`), *Mounjaro* (`$0 → $6.34B`), and *Farxiga* (`$0.74B → $5.29B`) powered growth, while *Trulicity* peaked in 2023 (`$7.36B`) before falling to `$5.45B` in 2024.
![Five Year Spend and GLP-1 Surge](visualizations/02_five_year_spend_and_glp1_surge_2020_2024.png)

### 3. WHO ATC Therapeutic Architecture (2023)
Route-aware ATC mapping (`99.94%` non-device drug spend coverage) highlights a **160.6x cost-per-fill divergence** between Oncology/Immunomodulating agents (`L`: `21.22%` spend on `0.84%` claims at **`$2,392.73/fill`**) and Cardiovascular therapies (`C`: `31.39%` of all claims on `7.20%` spend at **`$14.90/fill`**), with Alimentary/Metabolism (`A`) ranking #1 in spend (`26.32%`, `$55.99B`).
![WHO ATC Therapeutic Architecture](visualizations/03_who_atc_therapeutic_architecture_2023.png)

### 4. State Per-Capita vs. Total Spend Geography (50 States + DC, 2023)
Filtering strictly to **50 US States + DC (`$210.17B`, `98.81%`)**, **NY (`$897.79`), KY (`$854.45`), CT (`$844.35`), WV (`$814.71`), and AL (`$806.86`)** lead per-resident spend, whereas Top 10 populous states led by **CA (`$20.90B`, `#34` per-capita)** and **TX (`$14.87B`, `#39` per-capita)** drive **55.44%** of all 50+DC dollars *(denominator = US Census total resident population, not Part D enrollees)*.
![State Per Capita vs Total Spend](visualizations/04_state_per_capita_vs_total_spend_2023.png)

### 5. Prescribing Specialty Economics (2023)
The Top 15 specialties represent **89.5% (`$190.41B`)** of provider spend: Primary Care (`Internal Medicine $33.99B`, `Nurse Practitioner $32.98B`, `Family Practice $29.50B`) drives **45.4% of spend & 65.8% of claims** at `$41–$82/fill`, while **Hematology-Oncology (`$18.08B` at `$1,444.42/fill`)**, **Infectious Disease (`$818.88/fill`)**, and **Rheumatology (`$421.61/fill`, `95.5%` brand)** drive intense specialty fill economics.
![Specialty Prescribing Economics](visualizations/05_specialty_prescribing_economics_2023.png)

### 6. Pareto Drug Concentration & Spend Quadrants (2023)
Across `3,144` drug pairs, **Top 10 drugs drive 30.39% of spend**, **Top 100 drive 69.61%**, and **Top 250 drive 85.46%**. Across `944` major drugs (`>=$10M`, `98.6%` of spend), **Ultra-Specialty (`403` drugs)** drives **24.90% of spend on 0.63% of claims** (`$8,031` median fill), while **CMS `<11`-claim censoring** explains why provider rows capture `77.11%` of official spend vs. `86.20%` of claims.
![Pareto and Specialty Quadrant](visualizations/06_pareto_and_specialty_quadrant_2023.png)

---

## 📁 Repository Structure

```plaintext
medicare-part-d-analytics/
├── data/
│   ├── raw/                                               # Gitignored large raw CMS CSV, Parquet partitions & PDFs
│   │   ├── CMS_SPENDING_PROVENANCE.md                     # Official SHA-256 & CMS terms provenance
│   │   └── README_DATA_SOURCE.txt                         # Raw data placement & RAM-safe guide
│   └── processed/
│       ├── powerbi_star_schema/                           # 8 pre-built CSV tables (3 dims + 5 facts, $0.00 drift)
│       ├── sql_outputs/                                   # 20 exported CSV outputs (q01..q20)
│       ├── Medicare_Part_D_Executive_Workbook.xlsx        # 7-tab formatted Excel workbook (1,307 live formulas)
│       ├── sample_1000_rows.xlsx                          # Safe 1,000-row raw preview for quick inspection
│       ├── day1_schema_inspection.txt                     # Day 1 schema, null & suppression profiling log
│       ├── day2_warehouse_build_log.txt                   # Day 2 DuckDB/SQLite build & reconciliation audit
│       └── day5_sql_execution_log.txt                     # Day 5-6 20-query execution benchmark (9.08s, 20/20 PASS)
├── scripts/
│   ├── 00_acquire_cms_mirrors.py                          # Downloads CMS Spending CSV/PDFs, ATC & 2023 Parquet partitions
│   ├── 01_inspect_raw_data.py                             # Out-of-core DuckDB profiling & CMS reconciliation check
│   ├── 02_build_clean_warehouse.py                        # Builds DuckDB + SQLite + Star Schema CSVs (3-way & ATC overrides)
│   ├── 03_run_sql_analytics.py                            # Executes all 20 named SQL queries & exports sql_outputs/
│   ├── 04_generate_visualizations_and_workbook.py         # Generates 6 x 300 DPI PNGs & 7-tab Excel Executive Workbook
│   └── 05_generate_presentation_and_pbi_assets.py         # Generates 9-slide Consulting PPTX & Resume/LinkedIn Kit
├── sql/
│   ├── 01_core_kpis.sql                                   # q01–q05: Executive KPIs, 5-yr trend, suppression, 3-way, ATC audit
│   ├── 02_drug_and_atc_analysis.sql                       # q06–q10: Spend vs volume, ATC L1/L2, competition, Indian Pharma
│   ├── 03_geography_and_specialty.sql                     # q11–q15: 50+DC per-capita, partitions, specialty & cross-specialty
│   └── 04_high_cost_outliers_and_growth.sql               # q16–q20: Pareto curve, GLP-1 growth, unit-CAGR, quadrants, outliers
├── powerbi/
│   ├── medicare_consulting_theme.json                     # Ready-to-import Power BI executive color theme
│   └── dax_measures_copy_paste.dax                        # Column-verified DAX library + dim_year generator
├── visualizations/                                        # 6 publication-grade 300 DPI PNG charts
├── reports/
│   ├── Medicare_Part_D_Executive_Consulting_Brief.md      # Executive summary, 9 insights, 5 recommendations & caveats
│   ├── Medicare_Part_D_Executive_Consulting_Deck.pptx     # 9-slide 16:9 widescreen executive consulting presentation
│   ├── PowerBI_Dashboard_Build_Guide.md                   # Step-by-step Star Schema relationships, DAX & 4-page layout
│   ├── Interview_QA_Prep_Sheet.md                         # Plain-English technical defense + 12 ZS/IQVIA/Optum Q&As
│   └── Resume_and_LinkedIn_Kit.md                         # ATS resume bullets + LinkedIn project showcase post
├── requirements.txt
├── .gitignore
└── README.md
```

---

## 🛠️ Technical Implementation & Data Integrity Guardrails

1. **Out-of-Core Data Warehouse (`DuckDB` + `SQLite`):** Processed `26,794,878` state-partitioned Parquet rows (`338 MB`) under a `3 GB` memory cap with `DECIMAL(18,2)` exact monetary precision (`$0.00` drift across DuckDB, SQLite, and Power BI CSVs).
2. **Preventing Double-Counting (`is_overall = TRUE` vs. `FALSE`):** Isolated `Overall` aggregate rows for 2020–2024 macro/drug trend queries (`q02, q09, q17, q18, q20`) and `Manufacturer` rows (`is_overall = FALSE`) exclusively for company labeler benchmarks (`q10`).
3. **Strict CMS `<11` Privacy Handling:** Preserved `14,757,509` suppressed 2023 beneficiary counts (`55.08%`) and `2,000` 5-year drug-year counts strictly as `NULL` (zero `0`-imputation) and excluded partial beneficiary sums from patient-count claims.
4. **Pharmacotherapy & Clinical Overrides:** Curated `81` generic molecule overrides + `26` brand-route disambiguations (e.g., *Jakafi* `L01EJ` vs. *Opzelura* `D11AH`; *Restasis/Cequa* `S01XA` vs. systemic *Cyclosporine* `L04AD`) and separated `185` non-drug Medical Devices/Supplies.
5. **Anomaly & Denominator Discipline:** Segregated `395` CMS `outlier_flag = 1` drugs, `191` multiple-route (`*`) drugs, and EUA commercialization artifacts (*Lagevrio (Eua)*) from clean unit-price inflation rankings (`q18`), and documented US Census resident population denominators on state per-capita rankings (`q11`).

---

## 🚀 How to Run Locally

### Prerequisites
* Python **3.11+** installed (`pip install -r requirements.txt`)
* ~1.5 GB free disk space for raw Parquet partitions & processed databases

### End-to-End Execution
```bash
# 1. Clone the repository and enter project directory
git clone https://github.com/Shwetagupta01/medicare-part-d-analytics.git
cd medicare-part-d-analytics

# 2. Install Python dependencies (duckdb, pandas, pyarrow, openpyxl, matplotlib, seaborn, python-pptx)
pip install -r requirements.txt

# 3. Acquire official CMS 2020-2024 Spending CSV, 2023 Prescriber Parquets & WHO ATC/Census lookups
python scripts/00_acquire_cms_mirrors.py

# 4. Inspect schema, suppression & 2023 reconciliation
python scripts/01_inspect_raw_data.py

# 5. Build DuckDB warehouse, SQLite summary DB & 8 Power BI Star Schema CSVs
python scripts/02_build_clean_warehouse.py

# 6. Execute all 20 analytical SQL queries across sql/01..04.sql (exports sql_outputs/)
python scripts/03_run_sql_analytics.py

# 7. Generate all 6 publication-grade PNG charts & 7-tab formatted Excel Workbook
python scripts/04_generate_visualizations_and_workbook.py

# 8. Generate the 9-slide Executive Consulting PPTX & Resume/LinkedIn Kit
python scripts/05_generate_presentation_and_pbi_assets.py
```

---

## 👩‍🔬 Author & Contact

**Shweta Gupta**  
*Bachelor of Pharmacy (B.Pharm) Candidate | Healthcare & Life Sciences Data Analyst*  
* Zoetis Formulation R&D Industrial Trainee  
* Published Author (*STM Journals*)  
* Certified in Good Clinical Practice (NIDA CTN) & Advanced MS Excel  

📫 **LinkedIn:** [linkedin.com/in/shweta-gupta](https://linkedin.com/in/shweta-gupta)  
📧 **Email:** [gupta0111@gmail.com](mailto:gupta0111@gmail.com)
