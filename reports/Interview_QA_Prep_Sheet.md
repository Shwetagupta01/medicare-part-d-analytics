# Interview Preparation & Technical Defensibility Sheet
## Medicare Part D Prescribing & Drug Spend Analytics (2020–2024)

This guide gives **plain-English explanations** of every architectural, clinical, and statistical decision in this project, followed by **12 consulting & healthcare analytics interview Q&As** tailored to **ZS Associates, IQVIA, Axtria, EVERSANA, Trinity Life Sciences, SMSRC, and Optum**.

---

## Part 1: What We Built & Why (Plain-English Cheat Sheet)

### 1. Why DuckDB + Partitioned Parquet Instead of Naive Pandas?
* **The Problem:** The raw 2023 CMS *Medicare Part D Prescribers - by Provider and Drug* dataset has **26,794,878 rows** across 62 states/territories (`~1.5–3+ GB` uncompressed CSV). Calling `pd.read_csv()` on a 16 GB laptop (~6 GB free RAM) quickly triggers an Out-of-Memory crash.
* **What We Built:** We ingested **state-partitioned Parquet files (`338 MB` total)** using **DuckDB** configured with `memory_limit = '3GB'` and `preserve_insertion_order = false`. DuckDB streams and aggregates 26.8M rows out-of-core in seconds without ever loading all rows into Python RAM.

### 2. Why Both DuckDB AND SQLite?
* **DuckDB (`medicare_part_d_warehouse.duckdb`, 13 MB):** Columnar analytical (OLAP) engine ideal for fast multi-million-row aggregations, window functions, and reading Parquet partitions (`q01–q20` ran in **9.08 seconds total**).
* **SQLite (`medicare_part_d_summary.db`, 42 MB):** Lightweight row-based summary database holding the 14 aggregated fact, dimension, and data-quality tables (`$0.00` verified drift against DuckDB) for universal portability in Python, DB Browser, or downstream apps.

### 3. Why SQL CTEs and Window Functions (`RANK`, `DENSE_RANK`, `LAG`, Cumulative `SUM`)?
* **CTEs (`WITH ... AS`)** break complex healthcare logic into readable audit steps (e.g., filtering `is_overall = TRUE` first, computing medians, then segmenting quadrants).
* **Window Functions** compute rankings (`spend_rank` vs. `claims_rank` in `q06`), year-over-year growth (`LAG(total_spending_usd)` in `q02`, `q17`), and running Pareto shares (`SUM(...) OVER (ORDER BY total_drug_cost DESC ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)` in `q16`) in a single query pass without messy self-joins.

### 4. CMS `<11` Privacy Suppression & Strict `NULL` Preservation
* **Two CMS privacy rules apply:**
  1. **Row omission (`<11` claims):** Any prescriber-drug row with fewer than 11 claims in 2023 is omitted by CMS. Reconciling our 2023 Provider-and-Drug totals (`$212.69B`, `1.394B` claims) against the Official 2023 Drug Summary (`$275.81B`, `1.617B` claims) proves **77.11% spend coverage** and **86.20% claims coverage**. The missing **22.89% of spend** comes disproportionately from low-volume, high-cost specialty prescribing.
  2. **Beneficiary censoring (`<11` beneficiaries):** **14,757,509 rows (55.08%)** in 2023 (and **2,000 drug-years** in 2020–2024) have blank `Total Beneficiaries`. We kept all suppressed counts strictly as `NULL` (never `0`-imputed!) and **refused to sum `reported_bene_sum_partial` as "unique patients"** because patients visiting multiple doctors would be double-counted and suppressed rows ignored.

### 5. Why `Total 30-Day Fills` Is Better Than Raw `Total Claims`
* A chronic hypertension patient might receive a **90-day supply** (1 claim = 3.0 thirty-day fills), while an acute antibiotic or specialty oral oncolytic might be a **14- or 30-day supply** (1 claim = 1.0 thirty-day fill). Comparing cost per raw claim misleads across maintenance vs. acute/specialty drugs; **Cost per 30-Day Fill (`$82.73` overall; Brand `$793.62` vs. Generic `$14.13`)** normalizes supply duration fairly (`51.92` avg days per claim overall).

### 6. Gross Pre-Rebate Spending & `is_overall = TRUE` Guardrail
* CMS spending reflects **gross point-of-sale drug cost** (ingredient cost + dispensing fee + sales tax + vaccine admin fee) **before** confidential manufacturer rebates or DIR concessions.
* In the 2020–2024 drug spending file (`61,405` rows), every drug has an `Overall` row **plus** manufacturer labeler rows. Filtering **`is_overall = TRUE`** prevents 2x double-counting in macro totals (`$288.67B` in 2024), while **`is_overall = FALSE`** isolates individual labelers (`q10`).

### 7. Clinical Pharmacy Value-Add: Salt/Release Normalization & Route-Aware WHO ATC Overrides
* **3-Way Classifier:** Naive `Brand Name == Generic Name` misses salt/release variations (`Metoprolol Tartrate` vs. `Metoprolol Succinate ER`) and wrongly tags medical supplies (`Pen Needles`, `Alcohol Pads`) as generics. We isolated `185` **Medical Devices / Supplies (`$486M`)** and normalized salts/suffixes, achieving clean separation (`84.25%` Brand spend vs. `15.52%` Generic spend).
* **Route-Aware WHO ATC Enrichment:** Upstream RxNav matched generic molecules to ATC codes, but a molecule can have different ATC classes by route/brand. As a B.Pharm graduate, I curated **81 generic overrides + 26 brand-route overrides** (e.g., separating topical *Opzelura* `D11AH` from systemic *Jakafi* `L01EJ` for *Ruxolitinib*, and ophthalmic *Restasis* `S01XA` from systemic *Cyclosporine* `L04AD`), achieving **99.94% non-device drug spend ATC coverage**.

### 8. NDC Labeler Caveat (`Mftr_Name`) & Census Population Caveat
* **State Per-Capita Caveat:** Per-capita spend (`NY $897.79`, `KY $854.45`) uses **2023 US Census total resident population** as denominator because state Part D enrollee counts aren't in the dataset—so older-demographic states look higher per resident.
* **NDC Labeler Caveat:** CMS `Mftr_Name` is the **NDC package labeler**, not ultimate M&A parent corporation; divested or co-marketed NDCs are excluded unless explicitly mapped (`q10`).

---

## Part 2: 12 Targeted Life-Sciences Interview Q&As

### Q1 (ZS Associates — Commercial Strategy / Targeting)
**"Walk me through a healthcare analytics project you led end-to-end. How would a pharma commercial team use your Medicare Part D insights?"**  
> **Model Answer:** I built an end-to-end analytics pipeline over official CMS Medicare Part D data—combining **26.79M provider-drug rows (1.10M NPIs)** from 2023 with **5-year longitudinal spending (2020–2024, $288.67B in 2024)**. Using DuckDB out-of-core SQL and WHO ATC clinical enrichment (`99.94%` drug spend coverage), I identified two major commercial levers: first, extreme Pareto skew where **250 of 3,144 drugs drive 85.46% of spend**; second, cross-specialty spillover showing **57.4% of Eliquis spend** and **72.3% of Ozempic spend** originate from Primary Care (`IM, FP`) and Advanced Practice Providers (`NP, PA`) rather than Cardiology or Endocrinology. A ZS commercial team can directly use our `fact_2023_top_prescribers` (`18,459` top NPIs) and specialty matrices to shift call plans toward high-potential NPs (`211K` NPIs, `$32.98B`) and IM/FP deciles instead of over-indexing solely on subspecialists.

### Q2 (IQVIA — Real-World Data / Pharmacy Domain)
**"How did you classify Brand vs. Generic drugs in CMS Part D data, and what data traps did you catch?"**  
> **Model Answer:** CMS doesn't provide an explicit Brand/Generic flag in the Prescriber file, and naive `Brand Name = Generic Name` matching breaks on salt suffixes, extended-release tags, and non-drug items. I engineered a **3-way salt/formulation-normalized classifier** that first isolates **185 Medical Devices/Supplies (`$486M`, e.g., diabetic pen needles)** before normalizing salts and combo delimiters. That revealed **Brands (`10.96%` of claims) generate `84.25%` of gross spend at `$793.62 / 30-day fill`**, whereas **Generics (`88.69%` of claims) cost just `$14.13 / 30-day fill` weighted avg** (`$12.76` exact match up to `$56.15` across tiers)—a **56x fill-cost gap**.

### Q3 (IQVIA / Trinity — Therapeutic Classification)
**"Why couldn't you rely solely on generic-name matching to assign WHO ATC therapeutic classes?"**  
> **Model Answer:** Because the same active pharmaceutical ingredient can belong to completely different anatomical classes depending on formulation and route of administration! For example, *Ruxolitinib* is an oral JAK inhibitor for myelofibrosis under **Jakafi (`L01EJ` Oncology)**, but a topical dermatitis cream under **Opzelura (`D11AH` Dermatologicals)**. Similarly, *Cyclosporine* is systemic transplant immunosuppression (`L04AD`), whereas **Restasis/Cequa (`S01XA`)** are ophthalmic emulsions for dry eye. Using my B.Pharm background, I added **26 brand+route overrides** on top of **81 generic overrides**, boosting non-device drug ATC coverage to **99.94%**.

### Q4 (Optum / Payer Analytics — Actuarial & Formulary)
**"What happens if an analyst compares raw `Total Claims` across Cardiology and Oncology, and how did you fix that?"**  
> **Model Answer:** Comparing raw claims creates supply-duration bias because chronic maintenance generics (like *Atorvastatin* or *Lisinopril*) are often dispensed as 90-day fills, whereas specialty oncology agents are restricted to 30-day fills (`51.92` avg days supply overall). I standardized utilization to **Cost per 30-Day Fill** (`Total Drug Cost / Total 30-Day Fills`). That cleanly revealed a **160.6x therapeutic cost gap** between WHO ATC **Class L (Oncology/Immunomodulating: `$2,392.73/fill`, `21.22%` spend on `0.84%` claims)** and **Class C (Cardiovascular: `$14.90/fill`, `31.39%` claims on `7.20%` spend)**.

### Q5 (Optum / EVERSANA — Data Integrity & Privacy Rules)
**"Explain the CMS `<11` suppression rules and how they affect specialty drug analysis."**  
> **Model Answer:** CMS applies two `<11` privacy thresholds: first, it completely omits provider-drug rows with `<11` claims; second, it blanks out `Total Beneficiaries` whenever `<11` patients appear (`55.08%` of 2023 rows = `14.76M` rows). By reconciling 2023 Provider-and-Drug totals against the Official 2023 Drug Summary (`$212.69B` vs. `$275.81B`), I proved our provider file captures **86.20% of claims** but only **77.11% of spend**. That `9.09`-percentage-point gap occurs because ultra-high-cost rare/specialty drugs have small physician patient panels (`<11` claims/NPI) and get disproportionately censored—which is why I never imputed suppressed beneficiaries as `0` and never summed partial beneficiary counts as unique patients.

### Q6 (Axtria / ZS — Technical Data Engineering)
**"How did you process 26.8 million rows on a standard 16 GB laptop without crashing memory?"**  
> **Model Answer:** Loading a multi-GB 26.8M-row CSV into Pandas consumes excessive RAM for Python object strings. Instead, I stored the 2023 dataset as **62 state-partitioned Parquet files (`338 MB`)** and executed **DuckDB out-of-core SQL** with explicit `memory_limit = '3GB'` and `DECIMAL(18,2)` arithmetic. DuckDB reads only required Parquet columns via predicate pushdown and executes all 20 analytical SQL queries in **9.08 seconds** with **$0.00 financial rounding drift** against our SQLite summary warehouse.

### Q7 (EVERSANA / Trinity — Launch & Market Access)
**"What did your 2020–2024 longitudinal analysis show about GLP-1/GIP drugs and market dynamics?"**  
> **Model Answer:** Official CMS spending (`is_overall = TRUE`) jumped **+48.73% (`+$94.58B`)** from `$194.09B` (2020) to `$288.67B` (2024), led by cardiometabolic expansion: **Ozempic** surged from `$1.46B` to `$12.97B` (`+72.77%` CAGR), **Jardiance** from `$2.38B` to `$11.44B`, **Farxiga** from `$0.74B` to `$5.29B`, and **Mounjaro** from `$0` pre-May 2022 launch to `$6.34B` in 2024 (`+168.36%` YoY). At the same time, **Trulicity peaked at `$7.36B` in 2023 and dropped `-25.93%` to `$5.45B` in 2024**, showing real-time class cannibalization toward tirzepatide/semaglutide—while overall Part D spend growth moderated from `+15.03%` (2023) to `+4.66%` (2024) as generic *Lenalidomide* (`$2.64B`) scaled.

### Q8 (SMSRC / Indian Pharma & Cipla/Dr. Reddy's Strategy)
**"How do Indian generic manufacturers perform in US Medicare Part D compared to global innovators?"**  
> **Model Answer:** Filtering `is_overall = FALSE` across 2020–2024, **12 major Indian generic labeler groups** (*Aurobindo, Dr. Reddy's, Zydus, Lupin, Camber, Glenmark, Cipla, Sun Pharma, Unichem, Granules, Torrent, Biocon*) supplied **588.16M claims in 2024 — 34.36% of ALL Medicare Part D prescriptions** — yet captured only **$12.18B (`4.22%`) of gross spend** at **$20.70/claim** (`+9.97%` 4-yr growth). Meanwhile, **10 Global Innovators** captured **$152.74B (`52.91%`)** on **127.09M claims** at **$1,201.83/claim** (`58x` higher). Strategically, commodity `10+`-manufacturer generics average `$19.84/claim` (`$0.52/unit`), explaining why *Sun* and *Torrent* labelers declined while *Camber* (`+73.6%`), *Biocon* (`+64.6%`), and *Dr. Reddy's* (`$36.58/claim`) performed better via complex generics and biosimilars—subject to CMS's NDC labeler caveat.

### Q9 (ZS / Optum — SQL & Data Quality Trap)
**"What happens if someone sums the 2020–2024 CMS Drug Spending CSV directly in Excel or Power BI, and how did you prevent it?"**  
> **Model Answer:** They would **double-count the entire $288.67B US Part D market**! CMS includes both an `Overall` aggregate row (`is_overall = TRUE`) and individual manufacturer breakdown rows (`is_overall = FALSE`) for each multi-source drug in the same table (`61,405` rows). I enforced `is_overall = TRUE` in SQL queries `q02`, `q09`, `q17`, `q18`, `q20` and embedded `is_overall = TRUE()` directly inside Power BI `CALCULATE` DAX measures so users cannot accidentally double-count via slicers.

### Q10 (IQVIA / Axtria — Anomaly & Price Inflation Audit)
**"How did you avoid false positives when ranking 2020–2024 unit-price inflation leaders?"**  
> **Model Answer:** Raw unit-price CAGR (`q18`) is distorted by three CMS artifacts: (1) **`outlier_flag = 1`** (`395` drugs in 2024, up from `197` in 2020), (2) **`multiple_routes (*)`** where CMS mixes oral solids and injectables (`191` drugs, `$12.89B` in 2024, like *Ampicillin Sodium*), and (3) **EUA commercialization transitions** like **Lagevrio (Eua)** (`+1,856%` YoY jump when shifting from government supply to commercial pricing). I explicitly split `q18` into Clean Unit-Price Leaders (*Ultomiris* `+69.7%`, *Xpovio* `+46.2%`, *Zejula* `+25.0%`) versus Flagged/EUA Anomalies so leadership never acts on noisy artifacts.

### Q11 (Trinity / EVERSANA — Geographic Analytics & Denominator Discipline)
**"California spends $20.90B vs. New York's $17.57B—why does New York rank #1 per capita ($897.79) while California ranks #34 ($536.48)?"**  
> **Model Answer:** First, I separated the **50 US States + DC (`$210.17B`, `98.81%`)** from Territories, Military (`AA/AE/AP`), and Foreign partitions (`$2.52B`) so territories without Census baselines wouldn't break per-capita metrics. Second, per-capita spend divides Part D dollars by **2023 US Census total resident population**, not state Part D enrollees (which CMS omits). States like **NY (`$897.79`), KY (`$854.45`), CT (`$844.35`), and WV (`$814.71`)** have older age structures, higher Medicare Part D participation, or higher brand/fill intensity (`10.88` fills/cap in WV vs. `6.16` in CA), whereas younger, larger populations in CA and TX (`$487.63`, `#39`) dilute spend per total resident.

### Q12 (Axtria / Power BI Lead — BI Architecture)
**"How did you structure the Power BI Star Schema and why is `DECIMAL(18,2)` reconciliation important?"**  
> **Model Answer:** Rather than importing 26.8M raw rows into Power BI Desktop (which slows DAX and bloats `.pbix` size), I pre-aggregated **5 focused fact tables** (`fact_2023_drug_summary`, `fact_drug_spending_2020_2024`, `fact_2023_state_kpi`, `fact_2023_specialty_drug_top`, `fact_2023_top_prescribers`) connected via clean **1:Many single-direction relationships** to **3 normalized dimensions** (`dim_drug_atc`, `dim_state`, and `fact_2023_specialty_kpi` + a `dim_year` DAX table). Every fact table uses exact `DECIMAL(18,2)` sums reconciled to **$0.00 drift** against DuckDB so executive numbers match the SQL audit to the penny.
