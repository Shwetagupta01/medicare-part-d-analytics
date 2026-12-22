# Medicare Part D Prescribing & Drug Spend Report (2020 to 2024)

**Author:** Shweta Gupta (B.Pharm Student | Healthcare Data Analyst)  
**Data Used:** Official CMS Public Data: *2023 Medicare Part D Prescribers by Provider and Drug* (`26,794,878` rows; `1,104,162` prescribers) & *2020 to 2024 Medicare Part D Spending by Drug* (`3,625` drugs in 2024; `is_overall = TRUE`), enriched with RxNav WHO ATC categories and 2023 US Census state population data.

---

## Executive Summary

Between **2020 and 2024**, gross Medicare Part D prescription drug spending grew by **+$94.58 billion (+48.73%, 10.43% CAGR)**, rising from **$194.09B** in 2020 to **$288.67B** in 2024, while total prescription claims grew by **+17.69%** (`1.454B` to `1.712B` claims). Annual spending growth peaked in **2023 (+15.03% YoY)** and slowed to **+4.66% YoY in 2024** (`+$12.86B`) even as claim volume rose `+5.87% YoY`, reflecting biosimilar/generic entry (such as *Lenalidomide* and *Humira*) and shifting demand within GLP-1 drugs.

In the **2023 Prescribers** dataset (`$212.69B` gross spend across `1,393.57M` claims and `2,571.01M` 30-day fills, covering **77.11% of official 2023 Part D spend** and **86.20% of claims** after CMS `<11` claim privacy exclusions), spending is heavily concentrated across a small share of branded drugs, specialty categories, and single-source manufacturers:

| Key Area | Verified Metric (2023 / 2020 to 2024) | Main Takeaway |
| :--- | :---: | :--- |
| **2024 Gross Part D Spend** | **$288.67B** (`1,711.66M` claims) | **+48.73% (+$94.58B)** growth since 2020 (gross spend before rebates). |
| **Brand vs. Generic Split (2023)** | **84.25%** spend vs. **88.69%** claims | Brands (`10.96%` claims) cost **$793.62 / 30-day fill** vs. **$14.13** for generics (**56x gap**). |
| **Top Drug Concentration (2023)** | **Top 250 = 85.46%** of spend | Out of `3,144` drug pairs, Top 10 capture **30.39%** (`$64.64B`) and Top 100 capture **69.61%** (`$148.06B`). |
| **ATC Category Gap (`L` vs. `C`)** | **160.6x** cost difference | Cancer/immune drugs (`L`) average **$2,392.73/fill** (`21.22%` spend, `0.84%` claims) vs. Heart drugs (`C`) at **$14.90/fill**. |
| **Single-Source vs. Generics (2024)** | **$1,238.09** vs. **$19.84 / claim** | Single-source brands (`1 Mftr`) drive **83.26%** of 2024 spend (`$240.36B`); 10+ manufacturer generics drive **77.15%** of claims. |
| **Indian Generic Share (2024)** | **34.36% of all US claims** (`588.16M`) | 12 Indian generic labeler groups supply over 1 in 3 claims for **$12.18B (4.22% of spend)** at **$20.70/claim**. |
| **Primary Care vs. Hem-Onc** | **$41 to $82/fill** vs. **$1,444.42/fill** | IM, NP, and FP drive **45.35% of spend (`$96.46B`)** & **65.80% of claims**; Hem-Onc drives **8.50%** on **0.61%** of claims. |

---

## 9 Key Insights

### 1. Brand vs. Generic Cost Gap (56x Difference per 30-Day Fill)
After separating `185` non-drug **Medical Devices / Supplies** (`$486.00M`, `0.23%` of spend, `$52.14 / 30d fill`), **Branded drugs** (`1,887` pairs) make up only **10.96% of 2023 claims (`152.78M`)** and **8.78% of 30-day fills**, yet account for **84.25% of gross spend (`$179.20B`)** at **$793.62 per 30-day fill**. Meanwhile, **Generic drugs** (`1,072` pairs) fill **88.69% of prescriptions (`1,235.94M` claims)** and **90.86% of 30-day fills** for just **15.52% of spend (`$33.01B`)**, averaging **$14.13 per 30-day fill**. Every drug in the **Top 10 by Spend** is branded (led by *Eliquis* at `$17.39B`), while every drug in the **Top 10 by Volume** is generic (led by *Atorvastatin* at `67.63M` claims / `$5.95/fill`, *Amlodipine* at `46.60M` / `$3.58/fill`, and *Levothyroxine* at `40.91M` / `$6.78/fill`).

### 2. Cardiometabolic & GLP-1 Growth (with Market Switching in 2024)
From 2020 to 2024 (`is_overall = TRUE`), diabetes and heart-failure drugs drove the largest dollar increases in Medicare Part D:
* **Ozempic (*Semaglutide*):** Grew **+790.9%** from **$1.46B** (2020) to **$12.97B** (2024), a **+$11.51B** increase (`72.77%` 4-yr spend CAGR), driven by claim growth (`1.20M` to `10.42M` claims) even as unit price fell `-8.31%` CAGR.
* **Eliquis (*Apixaban*):** Ranked #1 overall each year, growing **+$10.84B** (**$9.94B to $20.77B**, `+20.25%` CAGR).
* **Jardiance (*Empagliflozin*) & Farxiga (*Dapagliflozin*):** SGLT2 inhibitors grew rapidly across diabetes, heart failure, and kidney disease. *Jardiance* grew **+$9.06B** (**$2.38B to $11.44B**, `+48.12%` CAGR) and *Farxiga* grew **+$4.55B** (**$0.74B to $5.29B**, `+63.70%` CAGR).
* **Mounjaro (*Tirzepatide*) vs. Trulicity (*Dulaglutide*):** *Mounjaro* rose from **$0** (before its May 2022 launch) to **$0.14B** (2022), **$2.36B** (2023), and **$6.34B** (2024, **+168.36% YoY**). At the same time, *Trulicity* peaked in 2023 at **$7.36B** and dropped **-25.93% YoY** to **$5.45B** in 2024 as prescribers switched to newer GLP-1/GIP therapy.

### 3. High Spend Concentration Across 3,144 Drugs
Across all `3,144` brand/generic pairs in 2023:
* **Top 1 Drug (*Eliquis*):** **8.18%** (`$17.39B`) of provider spend.
* **Top 10 Drugs (`0.32%` of pairs):** **30.39%** (`$64.64B`) of spend on **4.10%** of claims.
* **Top 100 Drugs (`3.18%` of pairs):** **69.61%** (`$148.06B`) of spend on **29.09%** of claims.
* **Top 250 Drugs (`7.95%` of pairs):** **85.46%** (`$181.76B`) of spend on **62.12%** of claims.

In a 2x2 median split of the **944 major drugs (`>= $10M` spend, `98.63%` or `$209.78B` of provider spend)**, **69 Blockbusters** capture **49.83% (`$104.54B`)** of spend (`$777.23` median 30d fill), while **403 Ultra-Specialty drugs** capture **24.90% (`$52.24B`)** on just **0.63% of claims (`8.53M`)** at a median **$8,031.01 per 30-day fill** (led by rare enzyme therapies like *Revcovi* at `$373,595/fill` and *Myalept* at `$170,438/fill`). Meanwhile, **403 Workhorse generics** fill **93.11% of claims (`1.269B`)** for **24.62% (`$51.65B`)** of spend (`$29.92` median fill).

### 4. Oncology/Immunology (`L`) vs. Cardiovascular (`C`): 160.6x Fill-Cost Gap
After applying `81` generic and `26` route-specific brand WHO ATC fixes (reaching **99.94%** non-device drug spend coverage, such as separating topical *Opzelura* `D11AH` from oral *Jakafi* `L01EJ`, and ophthalmic *Restasis* `S01XA` from systemic *Cyclosporine* `L04AD`), three ATC Level 1 groups make up **59.96%** of 2023 spend:
1. **Class `A` (Alimentary Tract & Metabolism):** **$55.99B (26.32% spend)** on `14.27%` of claims (`$146.44/fill`), led by Diabetes (`A10`: `$48.15B`, `98.18%` brand spend).
2. **Class `L` (Antineoplastic & Immunomodulating):** **$45.13B (21.22% spend)** on just **0.84% of claims (`11.65M`)**, averaging **$2,392.73 per 30-day fill** (`L04` Immunosuppressants `$23.15B` at `$4,398.13/fill`; `L01` Antineoplastics `$16.08B` at `$2,421.33/fill`).
3. **Class `B` (Blood & Blood Forming Organs):** **$26.41B (12.42% spend)** on `3.31%` of claims (`$312.07/fill`), led by `B01` Antithrombotics (`$25.08B`, *Eliquis* & *Xarelto*).

By comparison, **Class `C` (Cardiovascular)** handles **31.39% of all prescriptions (`437.49M` claims; `1,028.10M` 30d fills)** for just **7.20% of spend (`$15.31B`)** at **$14.90 per 30-day fill** (`98.42%` generic claims share), a **160.6x** fill-cost difference compared to Class `L`.

### 5. Generic Competition Reduces Unit Prices by 50x in 2024
Grouping all `3,625` drugs in the 2024 CMS spending table (`is_overall = TRUE`) by manufacturer count (`Tot_Mftr`):
* **Single-Source Brands (`1 Mftr`, `2,067` drugs):** Capture **$240.36B (83.26% of 2024 spend)** on `11.34%` of claims, averaging **$1,238.09/claim** (median `$26.18 / dosage unit`).
* **Multi-Source Generics (`10+ Mftrs`, `315` drugs):** Fill **77.15% of all 2024 claims (`1,320.63M`)** for **$26.20B (9.08% of spend)**, averaging **$19.84/claim** (median **$0.52 / dosage unit**, **50x lower** than single-source brands).

### 6. Indian Generic Manufacturers Supply 34.4% of US Medicare Claims on 4.2% of Spend
Comparing `10` Global Innovator labeler groups against `12` major Indian Generic NDC labeler groups (`is_overall = FALSE`, 2020 to 2024):
* **12 Indian Generic Labelers** (*Aurobindo, Dr. Reddy's, Zydus, Lupin, Camber/Hetero, Glenmark, Cipla, Sun Pharma, Unichem, Granules, Torrent, Biocon*): Supplied **588.16M claims in 2024 (34.36% of all 1.712B Medicare Part D prescriptions**, `2.554B` total claims 2020 to 2024) while collecting **$12.18B (4.22% of 2024 spend)** at **$20.70/claim** (`+9.97%` spend growth since 2020). *Aurobindo* led volume (`150.87M` claims; `$2.56B`), *Dr. Reddy's* led per-claim value among top volume peers (`$36.58/claim`; `$1.67B`), and *Cipla USA* delivered `31.20M` claims (`$758.75M` at `$24.32/claim`).
* **10 Global Innovators** (*BMS/Celgene, AbbVie/Allergan, Novo Nordisk, Boehringer Ingelheim, Eli Lilly, Janssen, AstraZeneca, Pfizer, Merck, Gilead*): Generated **$152.74B in 2024 (52.91% of all Part D spend)** on **127.09M claims (`7.43%`)** at **$1,201.83/claim** (**58.0x higher revenue per claim** and **+67.63% 4-year growth**, led by *AstraZeneca* `+118.1%`, *Boehringer Ingelheim* `+107.2%`, *Eli Lilly* `+97.9%`, and *Novo Nordisk* `+78.4%`).

### 7. Prescribing Specialties: Primary Care Drives Volume and Blockbuster Reach
The Top 15 prescribing specialties account for **89.52% (`$190.41B`)** of 2023 provider spend (`Top 25 = 96.34%`):
* **Primary Care (`IM + NP + FP`):** Drives **45.35% (`$96.46B`)** of total spend and **65.80%** of claims (`$41.31 to $82.22 / 30d fill`). Nurse Practitioners rank **#2 in total spend (`$32.98B`, `211,300` NPIs)** ahead of Family Practice (`$29.50B`).
* **Specialty Intensity:** *Hematology-Oncology* (`11,837` NPIs) drives **$18.08B (`8.50%`)** at **$1,444.42/fill** and **$1.53M spend/prescriber** (`35x` Family Practice fill cost), while *Rheumatology* (`95.51%` brand share, `$421.61/fill`) and *Infectious Disease* (`$818.88/fill`, `92.66%` brand) show very high brand dependence.
* **Cross-Specialty Prescribing (`q15`):** **57.4% of *Eliquis* spend (`$9.99B`)** comes from `IM + FP + NP + PA` rather than Cardiology (`31.42%`), and **72.3% of *Ozempic* spend (`$6.17B`)** comes from `FP + IM + NP` compared to Endocrinology (`16.04%`).

### 8. State Rankings: Total Spend vs. Per-Person Spend
Filtering strictly to the **50 US States + DC** (`$210.17B`, `98.81%` of provider spend; separating `$2.52B` in Territories/Military/Foreign), the Top 10 populous states account for **55.44% (`$116.51B`)** led by **California (`$20.90B`, `9.95%`)**, **New York (`$17.57B`)**, **Florida (`$15.60B`)**, and **Texas (`$14.87B`)**. Per resident, however, **New York (`$897.79/resident`)**, **Kentucky (`$854.45`)**, **Connecticut (`$844.35`)**, **West Virginia (`$814.71`)**, and **Alabama (`$806.86`)** rank highest, while California ranks **#34 (`$536.48`)** and Texas **#39 (`$487.63`)** due to age demographics and prescription volume per person (`10.88` fills/resident in WV vs. `5.84` in TX).

### 9. Separating Real Unit-Price Growth from CMS Data Artifacts
Checking longitudinal outliers (`q18`, `q20`) separates true unit-price leaders (*Ultomiris* `+69.65%` 4-yr unit CAGR, *Xpovio* `+46.15%`, *Zejula* `+25.00%`, *Erleada* `+21.95%`) from data artifacts: **395 CMS `outlier_flag = 1` drugs in 2024** (`10.90%` of drugs), **191 multiple-route (`*`) drugs** (`$12.89B`), and EUA-to-commercial shifts like ***Lagevrio (Eua)*** (`+1,856%` YoY unit jump when moving from government supply to commercial pricing). Also, CMS `<11` claim privacy filtering removes **22.89% of spend (`$63.12B`)** vs. **13.80% of claims** because rare specialty drugs prescribed in small volumes are filtered out more often.

---

## 5 Practical Recommendations

1. **Focus Formulary Management on Top 250 Drugs & GLP-1s:**
   * Payers get the biggest impact by focusing prior authorization and rebate reviews on the **Top 100 to 250 drugs** (`69.6% to 85.5%` of spend), especially managing the shift within Diabetes/GLP-1s (*Trulicity* `-25.9%` vs. *Mounjaro* `+168.4%` and *Ozempic* `+41.1%`).
2. **Include Primary Care, NPs & PAs in Brand Outreach:**
   * For cardiometabolic brands (*Eliquis*, *Ozempic*, *Jardiance*, *Trelegy*), specialist-only teams miss **57% to 72%** of Part D spend. Field teams should include **Internal Medicine, Family Practice, Nurse Practitioners (`211,300` NPIs, `$32.98B`), and Physician Assistants (`106,533` NPIs, `$11.86B`)**.
3. **Shift Generic Strategy Toward Complex Formulations:**
   * Standard `10+` manufacturer oral generics face steep price pressure (`$19.84/claim`, `$0.52/unit`), leading to flat or declining revenue despite high volume. Generic companies can improve margins by focusing on **limited-competition (`2 to 3` manufacturers) inhalers, injectables, and biosimilars** (`$125 to $946/claim`).
4. **Support Patient Affordability for Specialty Drugs:**
   * For **Ultra-Specialty therapies** (`$8,031` median fill cost), patient support programs and copay navigation matter most in high-spend states (**NY, KY, CT, WV, AL, PA**) and among smaller clinics.
5. **Next Step: Prescriber-Level Targeting:**
   * Use `fact_2023_top_prescribers.csv` (`18,459` top spend/claim NPIs) to rank top prescribers by state and specialty for targeted outreach.

---

## Data Limitations & Notes

| Limitation / Rule | Impact in This Dataset | How It Was Handled |
| :--- | :--- | :--- |
| **Gross Spend (Before Rebates)** | `$288.67B` (2024) / `$212.69B` (2023) are point-of-sale gross amounts | Clearly noted that manufacturer rebates and DIR fees are not included. |
| **Overall vs. Manufacturer Rows** | `61,405` rows in 2020 to 2024 table mix `Overall` and manufacturer rows | Filtered `is_overall = TRUE` for macro/drug totals and `is_overall = FALSE` for company comparisons. |
| **CMS `<11` Claim Filtering (2023)** | Provider file covers **77.11%** (`$212.69B`/`$275.81B`) of spend & **86.20%** of claims | Documented the `$63.12B` (`22.89%`) gap concentrated in rare/low-volume specialty drugs. |
| **CMS `<11` Patient Suppression** | **14,757,509 (55.08%)** of 2023 rows & **2,000** 5-yr rows have NULL patients | Kept strictly as `NULL` (never replaced with `0` or summed as unique patients). |
| **Census Population Denominator** | State per-capita rates use 2023 US Census total population (`n = 51`) | Noted that state Part D enrollee counts are not included in this file, so older states rank higher. |
| **Labeler vs. Parent Company** | CMS `Mftr_Name` lists the NDC package labeler | Documented exact matched labeler strings (`q10`) and noted excluded/divested NDCs. |
