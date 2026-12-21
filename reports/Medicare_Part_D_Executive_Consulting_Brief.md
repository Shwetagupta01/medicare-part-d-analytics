# Executive Consulting Brief
## US Medicare Part D Prescribing & Drug Spend Economics (2020–2024): Therapeutic Concentration, Specialty Cost Drivers & Generic Supply Dynamics

**Author:** Shweta Gupta (B.Pharm Candidate | Healthcare Data Analyst)  
**Target Audience:** Life Sciences Commercial Strategy, Market Access / Payer Analytics, & Pharma Portfolio Leadership  
**Data Foundation:** Official CMS Public Use Data — *2023 Medicare Part D Prescribers by Provider and Drug* (`26,794,878` rows; `1,104,162` NPIs) & *2020–2024 Medicare Part D Spending by Drug* (`3,625` drugs in 2024; `is_overall = TRUE`) enriched with RxNav WHO ATC & 2023 US Census population tables.

---

## Executive Summary

Across calendar years **2020–2024**, official gross Medicare Part D prescription drug spending expanded by **+$94.58 billion (+48.73%, 10.43% CAGR)**—climbing from **$194.09B** in 2020 to **$288.67B** in 2024—even as prescription claim volume rose only **+17.69%** (`1.454B` to `1.712B` claims). Notably, year-over-year spending growth peaked in **2023 (+15.03% YoY)** before moderating sharply to **+4.66% YoY in 2024** (`+$12.86B`) despite accelerating claim volume (`+5.87% YoY`), signaling early structural shifts from biosimilar/generic competition (e.g., *Lenalidomide*, *Humira* stabilization) and GLP-1 class rotation.

Granular provider-level analysis of **2023 CMS Part D Prescribers** (`$212.69B` gross spend across `1,393.57M` claims and `2,571.01M` standardized 30-day fills; representing **77.11% of official 2023 Part D spend** and **86.20% of claims** after CMS `<11`-claim privacy exclusions) reveals an extreme structural asymmetry across products, therapeutic classes, prescribing specialties, and manufacturers:

| Strategic Market Dimension | Verified Metric (2023 / 2020–2024) | Commercial & Payer Implication |
| :--- | :---: | :--- |
| **Official 2024 Part D Gross Spend** | **$288.67B** (`1,711.66M` claims) | **+48.73% (+$94.58B)** growth since 2020; pre-rebate gross point-of-sale spend. |
| **Brand vs. Generic Asymmetry (2023)** | **84.25%** spend vs. **88.69%** claims | Brands (`10.96%` claims) cost **$793.62 / 30d fill** vs. **$14.13** weighted avg for Generics (**56x gap**). |
| **Pareto Drug Concentration (2023)** | **Top 250 = 85.46%** of spend | Out of `3,144` drug pairs, Top 10 capture **30.39%** (`$64.64B`) and Top 100 capture **69.61%** (`$148.06B`). |
| **Therapeutic Fill-Cost Divergence** | **160.6x** (ATC Class `L` vs. `C`) | Oncology/Immuno (`L`) averages **$2,392.73/fill** (`21.22%` spend, `0.84%` claims) vs. Cardiovascular (`C`) at **$14.90/fill**. |
| **Single-Source vs. Commodity Generics ('24)** | **$1,238.09** vs. **$19.84 / claim** | Single-source brands (`1 Mftr`) drive **83.26%** of 2024 spend (`$240.36B`); 10+ manufacturer generics drive **77.15%** of claims. |
| **Indian Generic Footprint (2024)** | **34.36% of ALL US claims** (`588.16M`) | 12 Indian generic labeler groups supply over 1 in 3 Part D claims for just **$12.18B (4.22% of spend)** at **$20.70/claim**. |
| **Primary Care vs. Hem-Onc Specialty** | **$41–$82/fill** vs. **$1,444.42/fill** | IM, NP, & FP drive **45.35% of spend (`$96.46B`)** & **65.80% of claims**; Hem-Onc drives **8.50%** on **0.61%** of claims. |

---

## 9 Evidence-Backed Consulting Insights

### 1. Extreme Brand-vs-Generic Cost Asymmetry (56x Fill-Cost Gap)
Using a salt- and formulation-normalized 3-way product classifier isolating `185` non-drug **Medical Devices / Supplies** (`$486.00M`, `0.23%` spend, `$52.14 / 30d fill`), **Branded drugs** (`1,887` pairs) account for just **10.96% of 2023 claims (`152.78M`)** and **8.78% of 30-day fills**, yet consume **84.25% of gross Part D dollars (`$179.20B`)** at **$793.62 per 30-day fill**. Conversely, **Generic drugs** (`1,072` pairs) fulfill **88.69% of prescriptions (`1,235.94M` claims)** and **90.86% of 30-day fills** for just **15.52% of spend (`$33.01B`)**, averaging **$14.13 per 30-day fill** weighted across tiers (`$12.76` for exact-match generics up to `$56.15` across complex/truncated match tiers). Notably, every single drug in the **Top 10 Spend Leaders** is branded (led by *Eliquis* at `$17.39B`), while every single drug in the **Top 10 Volume Workhorses** is generic (led by *Atorvastatin* at `67.63M` claims / `$5.95/fill`, *Amlodipine* at `46.60M` / `$3.58/fill`, and *Levothyroxine* at `40.91M` / `$6.78/fill`).

### 2. Multi-Year Cardiometabolic & GLP-1/GIP Surge — Plus Within-Class Share Rotation in 2024
From 2020 to 2024 (`is_overall = TRUE`), cardiometabolic therapies accounted for the largest absolute dollar expansions in Medicare Part D:
* **Ozempic (*Semaglutide*):** Exploded **+790.9%** from **$1.46B** (2020) to **$12.97B** (2024) — a **+$11.51B** gain (`72.77%` 4-yr spend CAGR), driven entirely by volume expansion (`1.20M` to `10.42M` claims) even as CMS weighted unit price declined `-8.31%` CAGR.
* **Eliquis (*Apixaban*):** Remained #1 overall every year, growing **+$10.84B** (**$9.94B → $20.77B**, `+20.25%` CAGR).
* **Jardiance (*Empagliflozin*) & Farxiga (*Dapagliflozin*):** SGLT2 inhibitors scaled rapidly across diabetes, heart failure, and CKD indications — *Jardiance* grew **+$9.06B** (**$2.38B → $11.44B**, `+48.12%` CAGR) and *Farxiga* **+$4.55B** (**$0.74B → $5.29B**, `+63.70%` CAGR).
* **Mounjaro (*Tirzepatide*) vs. Trulicity (*Dulaglutide*):** *Mounjaro* surged from **$0** (pre-May 2022 launch) to **$0.14B** (2022), **$2.36B** (2023), and **$6.34B** (2024, **+168.36% YoY**). Concurrently, *Trulicity* peaked in 2023 at **$7.36B** before contracting **-25.93% YoY** to **$5.45B** in 2024 — demonstrating rapid prescriber switching toward newer dual-agonist efficacy.

### 3. Extreme Pareto & Quadrant Concentration Across 3,144 Drugs
Across all `3,144` brand/generic pairs in 2023 provider data, spending exhibits steep Pareto skew:
* **Top 1 Drug (*Eliquis*):** **8.18%** (`$17.39B`) of provider spend.
* **Top 10 Drugs (`0.32%` of pairs):** **30.39%** (`$64.64B`) of spend on just **4.10%** of claims.
* **Top 100 Drugs (`3.18%` of pairs):** **69.61%** (`$148.06B`) of spend on **29.09%** of claims.
* **Top 250 Drugs (`7.95%` of pairs):** **85.46%** (`$181.76B`) of spend on **62.12%** of claims.

In a 2×2 median-split quadrant analysis of the **944 major drugs (`>= $10M` spend, representing `98.63%` or `$209.78B` of provider spend)**, **69 Blockbusters** capture **49.83% (`$104.54B`)** of spend (`$777.23` median 30d fill), while **403 Ultra-Specialty drugs** capture **24.90% (`$52.24B`)** on just **0.63% of claims (`8.53M`)** at a median **$8,031.01 per 30-day fill** (topped by rare enzyme/orphan therapies like *Revcovi* at `$373,595/fill` and *Myalept* at `$170,438/fill`). Meanwhile, **403 Workhorse generics** deliver **93.11% of claims (`1.269B`)** for **24.62% (`$51.65B`)** of spend (`$29.92` median fill).

### 4. Oncology/Immunology (`L`) vs. Cardiovascular (`C`): The 160.6x Cost-per-Fill Divide
After applying `81` generic and `26` route-aware brand WHO ATC overrides (achieving **99.94%** non-device drug spend matching, e.g., separating topical *Opzelura* `D11AH` from systemic *Jakafi* `L01EJ`, and ophthalmic *Restasis* `S01XA` from systemic *Cyclosporine* `L04AD`), three ATC Level 1 classes dominate **59.96%** of 2023 spend:
1. **Class `A` (Alimentary Tract & Metabolism):** **$55.99B (26.32% spend)** on `14.27%` claims (`$146.44/fill`), anchored by Diabetes (`A10`: `$48.15B`, `98.18%` brand spend).
2. **Class `L` (Antineoplastic & Immunomodulating):** **$45.13B (21.22% spend)** on just **0.84% of claims (`11.65M`)**, averaging **$2,392.73 per 30-day fill** (`L04` Immunosuppressants `$23.15B` at `$4,398.13/fill`; `L01` Antineoplastics `$16.08B` at `$2,421.33/fill`).
3. **Class `B` (Blood & Blood Forming Organs):** **$26.41B (12.42% spend)** on `3.31%` claims (`$312.07/fill`), led by `B01` Antithrombotics (`$25.08B`, *Eliquis* & *Xarelto*).

By contrast, **Class `C` (Cardiovascular)** processes **31.39% of all prescriptions (`437.49M` claims; `1,028.10M` 30d fills)** for just **7.20% of dollars (`$15.31B`)** at **$14.90 per 30-day fill** (`98.42%` generic claims share) — a **160.6x** fill-cost divergence versus Class `L`.

### 5. Generic Competition Delivers 50x Unit-Price Compression in 2024
Evaluating all `3,625` drugs in 2024 official CMS spending (`is_overall = TRUE`) by manufacturer count (`Tot_Mftr`):
* **Single-Source Brands (`1 Mftr`, `2,067` drugs):** Capture **$240.36B (83.26% of all 2024 spend)** on `11.34%` of claims, averaging **$1,238.09/claim** (median `$26.18 / dosage unit`).
* **Commodity Multi-Source Generics (`10+ Mftrs`, `315` drugs):** Fulfill **77.15% of all 2024 claims (`1,320.63M`)** for **$26.20B (9.08% of spend)**, averaging **$19.84/claim** (median **$0.52 / dosage unit** — a **50x unit-price compression** vs. single-source brands).

### 6. Indian Generic Manufacturers Power 34.4% of US Medicare Volume on 4.2% of Dollars
Benchmarking `10` Global Innovator labeler groups against `12` major Indian Generic NDC labeler groups (`is_overall = FALSE`, 2020–2024) reveals a striking structural role split in US healthcare delivery:
* **12 Indian Generic Labelers** (*Aurobindo, Dr. Reddy's, Zydus, Lupin, Camber/Hetero, Glenmark, Cipla, Sun Pharma, Unichem, Granules, Torrent, Biocon*): Delivered **588.16M claims in 2024 — 34.36% of ALL 1.712B Medicare Part D prescriptions** (`2.554B` cumulative claims 2020–2024) — yet collected just **$12.18B (4.22% of 2024 spend)** at a weighted **$20.70/claim** (`+9.97%` spend growth since 2020). *Aurobindo* led volume (`150.87M` claims; `$2.56B`), while *Dr. Reddy's* led per-claim realization among top volume peers (`$36.58/claim`; `$1.67B`) and *Cipla USA* delivered `31.20M` claims (`$758.75M` at `$24.32/claim`).
* **10 Global Innovators** (*BMS/Celgene, AbbVie/Allergan, Novo Nordisk, Boehringer Ingelheim, Eli Lilly, Janssen, AstraZeneca, Pfizer, Merck, Gilead*): Generated **$152.74B in 2024 (52.91% of all Part D spend)** across just **127.09M claims (`7.43%`)** at **$1,201.83/claim** — a **58.0x higher revenue per claim** and **+67.63% 4-year growth** (led by *AstraZeneca* `+118.1%`, *Boehringer Ingelheim* `+107.2%`, *Eli Lilly* `+97.9%`, and *Novo Nordisk* `+78.4%`).

### 7. Cross-Specialty Prescribing Economics: Primary Care Owns Volume & Brand Spillover
The Top 15 prescribing specialties capture **89.52% (`$190.41B`)** of 2023 provider spend (`Top 25 = 96.34%`):
* **Primary Care Scale (`IM + NP + FP`):** Drive **45.35% (`$96.46B`)** of total spend and **65.80%** of claims (`$41.31–$82.22 / 30d fill`), with Nurse Practitioners now ranking **#2 in total spend (`$32.98B`, `211,300` NPIs)** ahead of Family Practice (`$29.50B`).
* **Subspecialty Fill Intensity:** *Hematology-Oncology* (`11,837` NPIs) drives **$18.08B (`8.50%`)** at **$1,444.42/fill** and **$1.53M spend/prescriber** (`35x` Family Practice fill cost), while *Rheumatology* (`95.51%` brand spend share, `$421.61/fill`) and *Infectious Disease* (`$818.88/fill`, `92.66%` brand) show extreme brand dependence.
* **Blockbuster Cross-Specialty Leakage:** Cross-specialty analysis (`q15`) shows **57.4% of *Eliquis* spend (`$9.99B`)** comes from `IM + FP + NP + PA` rather than Cardiology (`31.42%`), and **72.3% of *Ozempic* spend (`$6.17B`)** comes from `FP + IM + NP` versus Endocrinology (`16.04%`).

### 8. Geographic Divergence: Per-Capita Leaders vs. Population Volume Giants
Strictly filtering to the **50 US States + DC** (`$210.17B`, `98.81%` of provider spend; isolating `$2.52B` in Territories/Military/Foreign), the Top 10 populous states capture **55.44% (`$116.51B`)** led by **California (`$20.90B`, `9.95%`)**, **New York (`$17.57B`)**, **Florida (`$15.60B`)**, and **Texas (`$14.87B`)**. However, per-resident rankings flip: **New York (`$897.79/resident`)**, **Kentucky (`$854.45`)**, **Connecticut (`$844.35`)**, **West Virginia (`$814.71`)**, and **Alabama (`$806.86`)** lead nationally, whereas California ranks **#34 (`$536.48/cap`)** and Texas **#39 (`$487.63/cap`)** — reflecting age demographics, Part D enrollment penetration, and regional fill mix (`10.88` fills/cap in WV vs. `5.84` in TX).

### 9. Clean Unit-Price Inflation vs. Flagged CMS/EUA Artifacts & Censoring Skew
Rigorous longitudinal auditing (`q18`, `q20`) separates genuine unit-price leaders (*Ultomiris* `+69.65%` 4-yr unit CAGR, *Xpovio* `+46.15%`, *Zejula* `+25.00%`, *Erleada* `+21.95%`) from misleading CMS data artifacts — notably **395 CMS `outlier_flag = 1` drugs in 2024** (`10.90%` of drugs, up from `6.82%` in 2020), **191 multiple-route (`*`) drugs** (`$12.89B`), and EUA commercialization transitions like ***Lagevrio (Eua)*** (`+1,856%` YoY unit cost jump when shifting from government procurement to commercial pricing). Furthermore, CMS `<11`-claim provider censoring omits **22.89% of spend (`$63.12B`)** versus only **13.80% of claims** because rare/ultra-specialty drugs prescribed in small physician panels are disproportionately filtered out.

---

## 5 Actionable Strategic Recommendations

1. **Payer / PBM Formulary & Utilization Management (UM) Strategy — Target Top 250 Pareto & GLP-1 Switching:**
   * Focus prior-authorization (PA), step-therapy, and IRA/manufacturer contracting resources on the **Top 100–250 drugs** driving **69.6%–85.5%** of spend rather than micro-managing generic formularies. Within Diabetes/Cardiometabolic (`A10`, `$48.15B`), actively manage GLP-1 class transitions (*Trulicity* `-25.9%` decline vs. *Mounjaro* `+168.4%` surge and *Ozempic* `+41.1%` growth) via indication-gated PA and outcomes-linked rebates.
2. **Pharma Commercial Launch & Omnichannel HCP Targeting — Reallocate Field Force to Primary Care & APPs:**
   * For cardiometabolic and primary-care-adjacent brands (*Eliquis*, *Ozempic*, *Jardiance*, *Trelegy*), specialist-only field teams miss **57%–72%** of Part D revenue. Commercial teams should weight call plans toward **Internal Medicine, Family Practice, and especially Nurse Practitioners (`211,300` NPIs, `$32.98B`) & Physician Assistants (`106,533` NPIs, `$11.86B`)**, reserving high-touch oncology/rheumatology medical science liaisons (MSLs) for subspecialty pockets (`Hem-Onc`, `Rheum`, `GI`).
3. **Generic Supply-Chain & Complex-Generic Portfolio Strategy (Indian Pharma Implications):**
   * Commodity `10+`-manufacturer oral solids face severe price compression (`$19.84/claim`, `$0.52/unit`), causing flat or shrinking revenue despite massive volume (*Sun Pharma* `-41.6%`, *Torrent* `-44.1%`, *Zydus* `-3.7%` across tracked NDC labelers). Indian generic manufacturers should pivot R&D toward **Limited-Competition (`2–3 Mftrs`) complex formulations, inhalers, long-acting injectables, and biosimilars** (where weighted claim values reach `$125–$946/claim`), while optimizing supply reliability across the `588M`-claim US base.
4. **Specialty Patient Hub, Affordability & Geographic Access Support:**
   * For **Ultra-Specialty (`L04`, `L01`, orphan enzyme) therapies** (`$8,031` median fill cost), launch integrated patient reimbursement hubs and Medicare Part D redesign / OOP cap navigation services focused on high-intensity states (**NY, KY, CT, WV, AL, PA**) and low-volume prescribers whose patients face steep benefit-design friction.
5. **Next-Step Project 3 Bridge — Prescriber-Level HCP Decile Segmentation (`1.10M` NPIs):**
   * Operationalize the exported `fact_2023_top_prescribers.csv` (`18,459` Top-10K spend/claims NPIs) and DuckDB `v_prescribers_2023_enriched` view to build a **ZS/IQVIA-style Decile & Specialty Target Matrix** (identifying top 1–3 decile prescribers of *Eliquis*, *Jardiance*, *Trelegy*, and *Ozempic* at ZIP/state-specialty grain).

---

## Explicit CMS Data Limitations & Reconciliation Matrix

| Limitation / Rule | Quantitative Impact in This Project | Required Analytical Mitigation |
| :--- | :--- | :--- |
| **Gross Pre-Rebate Spending** | All `$288.67B` (2024) / `$212.69B` (2023) figures reflect point-of-sale gross cost | Explicitly disclaim exclusion of confidential manufacturer rebates & DIR fees; never represent as net plan spend. |
| **Overall vs. Manufacturer Double-Counting** | `61,405` rows in 2020–2024 table include both `Overall` and labeler rows | Filter `is_overall = TRUE` for macro/drug totals; filter `is_overall = FALSE` for manufacturer benchmarks. |
| **CMS `<11`-Claim Omission (2023)** | Provider-Drug captures **77.11%** (`$212.69B`/`$275.81B`) of spend & **86.20%** of claims | Disclose `$63.12B` omission gap (`22.89%`), concentrated in low-volume specialty prescribing. |
| **CMS `<11`-Beneficiary Suppression** | **14,757,509 (55.08%)** of 2023 rows & **2,000** 5-yr drug-years have NULL beneficiaries | Preserve strictly as `NULL` (zero `0`-imputation); **never** sum across prescribers as unique patient counts. |
| **Census Population Denominator** | State per-capita metrics use 2023 US Census resident pop (`n = 51` states+DC) | Disclose that Part D enrollee counts by state are absent; older states rank higher per resident. |
| **NDC Package Labeler vs. M&A Parent** | CMS `Mftr_Name` identifies NDC labeler, not ultimate corporate parent | Disclose exact matched labeler strings (`q10`) and note exclusion of divested/unmapped NDCs. |
