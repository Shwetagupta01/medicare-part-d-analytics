# Resume Bullets & LinkedIn Project Showcase Kit
## Project 1: US Medicare Part D Prescribing & Drug Spend Analytics (2020–2024)

All numbers below come strictly from verified SQL and warehouse outputs (`$0.00` numerical drift). Frame this project honestly on your resume as an **Independent Healthcare Analytics Capstone Project (Official CMS Public Use Data)**—never as paid client work.

---

## 1. ATS-Optimized Resume Bullets (Copy-Paste Options)

### Option A — Consulting & Commercial Analytics Focus (ZS Associates, IQVIA, Axtria, EVERSANA, Trinity, SMSRC)
**US Medicare Part D Prescribing & Drug Spend Analytics | Python, DuckDB, SQL, Power BI, MS Excel** *(Independent Capstone)*
* Engineered an out-of-core **DuckDB & SQLite** pipeline over **26.79M CMS prescriber-drug records (1.10M NPIs; $212.69B)** and **5-year drug spending ($288.67B in 2024)**, cutting memory footprint under 3 GB while maintaining `$0.00` monetary reconciliation.
* Applied B.Pharm clinical domain knowledge to build a **3-way Brand/Generic/Device classifier** and **107 route-aware WHO ATC overrides** (e.g., *Jakafi* `L01EJ` vs. *Opzelura* `D11AH`), reaching **99.94% drug-spend coverage** and surfacing a **160.6x fill-cost gap** between Oncology (`$2,393/fill`) and Cardiovascular (`$14.90/fill`).
* Executed **20 analytical SQL queries** (CTEs, window functions, Pareto curves) revealing **85.46% spend concentration in Top 250 drugs**, **57%–72% primary-care/APP spillover** for *Eliquis* & *Ozempic*, and **34.4% US prescription volume share across 12 Indian generic labelers**.

### Option B — Compact 2-Bullet Version (For Strict 1-Page Freshers Resume)
**US Medicare Part D Drug Spend & Prescribing Analytics | Python, SQL (DuckDB/SQLite), Excel, Power BI**
* Built a reproducible SQL/Python analytics pipeline across **26.79M CMS Part D records (`1.10M` prescribers)** and **2020–2024 spending (`$288.67B`)**, enforcing `<11`-claim privacy suppression checks, `is_overall = TRUE` deduplication, and **99.94% route-aware WHO ATC mapping**.
* Delivered an executive consulting brief, **7-tab Excel model (`1,307` formulas)**, and Power BI star schema highlighting **56x Brand-vs-Generic fill-cost asymmetry**, GLP-1 growth rotation (*Ozempic* `$1.46B → $12.97B`), and **57%–72% primary-care prescribing spillover** for top cardiometabolic brands.

---

## 2. LinkedIn Project Showcase Post (Ready to Publish Once GitHub Link Is Live)

> **Can a 26.8-million-row public healthcare dataset explain why US drug spending hit $288.7B—and where Indian pharma & life-sciences commercial teams fit in?**
>
> I just wrapped up my end-to-end healthcare analytics capstone analyzing **CMS Medicare Part D Prescribers (2023: 26,794,878 rows across 1.10M+ NPIs)** alongside **5-year longitudinal Drug Spending (2020–2024)** using **Python, DuckDB, SQLite, SQL, Excel, and Power BI**.
>
> Here are 5 consulting insights that stood out from the numbers:
>
> 1️⃣ **Extreme Brand vs. Generic Asymmetry (56x gap):** Branded therapies represent just **10.96% of claims** yet consume **84.25% of gross spend ($179.20B)** at **$793.62 per 30-day fill**, while generics handle **88.69% of prescriptions** for **15.52% of spend** (after isolating 185 medical devices/supplies).
>
> 2️⃣ **Oncology/Immunology (`L`) vs. Cardiovascular (`C`) = 160.6x Fill-Cost Divide:** Once route-aware WHO ATC clinical overrides are applied (e.g., separating oral *Jakafi* `L01EJ` from topical *Opzelura* `D11AH`, and ophthalmic *Restasis* `S01XA` from systemic *Cyclosporine*), Class `L` averages **$2,392.73/30d fill** (21.2% of spend on 0.84% of claims) vs. **$14.90/30d fill** for Cardiovascular (31.4% of all claims).
>
> 3️⃣ **GLP-1 & Cardiometabolic Surge + Class Rotation:** From 2020–2024, gross Part D spend rose **+48.7% ($194.1B → $288.7B)** led by *Ozempic* (`$1.46B → $12.97B`), *Eliquis* (`$9.94B → $20.77B`), *Jardiance* (`$2.38B → $11.44B`), and *Mounjaro* (`$0 → $6.34B`)—while *Trulicity* peaked in 2023 (`$7.36B`) before pulling back `-25.9%` in 2024.
>
> 4️⃣ **Primary Care & APPs Drive Blockbuster Reach:** **57.4% of *Eliquis* spend** and **72.3% of *Ozempic* spend** come from Internal Medicine, Family Practice, Nurse Practitioners (`211K NPIs`, #2 overall at `$32.98B`), and PAs—showing why specialist-only targeting misses most commercial demand.
>
> 5️⃣ **Indian Generic Suppliers Power 1 in 3 US Part D Prescriptions:** Across 2024 CMS labeler records, **12 Indian generic groups** (*Aurobindo, Dr. Reddy's, Zydus, Lupin, Camber, Glenmark, Cipla, Sun Pharma*, etc.) fulfilled **34.36% of all US Medicare claims (588.2M)** for just **4.22% of gross dollars ($12.18B at $20.70/claim)**, underscoring commodity oral-solid compression vs. complex-generic opportunities.
>
> 🛠️ **Engineering & Data Integrity Highlights:** Out-of-core DuckDB queries under 3 GB RAM, `DECIMAL(18,2)` zero-drift reconciliation against SQLite, strict preservation of `14.76M` CMS `<11`-beneficiary NULLs, `is_overall = TRUE` double-count guards, and `1,307` live Excel formulas.
>
> 🔗 Full code, 20 SQL queries, consulting brief & visual gallery on GitHub: https://github.com/Shwetagupta01/medicare-part-d-analytics
>
> Always happy to connect with folks in **Life Sciences Consulting, Commercial Analytics, Market Access, and Pharma Strategy**!
>
> `#HealthcareAnalytics #PharmaConsulting #MedicarePartD #SQL #Python #PowerBI #MarketAccess #BPharm #LifeSciencesConsulting #IQVIA #ZSAssociates`
