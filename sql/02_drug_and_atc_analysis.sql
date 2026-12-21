-- ============================================================================
-- SQL FILE 02: DRUG UTILIZATION, WHO ATC CONCENTRATION & MANUFACTURER BENCHMARKS
-- Warehouse: data/processed/medicare_part_d_warehouse.duckdb
-- ============================================================================

-- @query_name: q06_top_25_drugs_spend_vs_volume_2023
-- @title: Top 2023 Drugs by Gross Spend vs Prescription Volume
-- @description: Compares spend rank vs claims rank (highlights high-cost brands vs high-volume generics) using route-aware ATCs.
WITH ranked AS (
    SELECT
        brand_name,
        generic_name,
        brand_generic_proxy,
        atc_level_1_label,
        atc_level_2_label,
        distinct_prescribers,
        total_claims,
        total_30day_fills,
        CAST(total_drug_cost AS DECIMAL(18,2)) AS total_drug_cost,
        avg_cost_per_claim,
        avg_cost_per_30day_fill,
        ROUND(100.0 * total_drug_cost / SUM(total_drug_cost) OVER (), 2) AS pct_of_2023_spend,
        ROUND(100.0 * total_claims / SUM(total_claims) OVER (), 2) AS pct_of_2023_claims,
        RANK() OVER (ORDER BY total_drug_cost DESC) AS spend_rank,
        RANK() OVER (ORDER BY total_claims DESC) AS claims_rank
    FROM fact_2023_drug_summary
)
SELECT
    spend_rank,
    claims_rank,
    CASE
        WHEN spend_rank <= 25 AND claims_rank <= 25 THEN 'Top 25 Spend & Claims'
        WHEN spend_rank <= 25 THEN 'Top 25 Spend Leader'
        ELSE 'Top 25 Volume Workhorse'
    END AS drug_profile_tier,
    brand_name,
    generic_name,
    brand_generic_proxy,
    atc_level_1_label,
    atc_level_2_label,
    distinct_prescribers,
    total_claims,
    pct_of_2023_claims,
    total_30day_fills,
    total_drug_cost,
    pct_of_2023_spend,
    avg_cost_per_claim,
    avg_cost_per_30day_fill
FROM ranked
WHERE spend_rank <= 25 OR claims_rank <= 25
ORDER BY LEAST(spend_rank, claims_rank), spend_rank;


-- @query_name: q07_who_atc_level1_concentration
-- @title: WHO ATC Level 1 Anatomical Class Spend & Volume Concentration (2023)
-- @description: Uses Clinical ATC Overrides (generic + brand-route, e.g. Jakafi->L, Restasis->S) & isolates Medical Device / Supply.
WITH tot AS (
    SELECT
        CAST(SUM(total_drug_cost) AS DECIMAL(18,2)) AS grand_cost,
        SUM(total_claims) AS grand_claims,
        SUM(total_30day_fills) AS grand_fills
    FROM fact_2023_drug_summary
)
SELECT
    COALESCE(atc_level_1_code, 'UNMAPPED') AS atc_level_1_code,
    atc_level_1_label,
    COUNT(*) AS distinct_drug_pairs,
    COUNT(DISTINCT generic_name_key) AS distinct_generics,
    SUM(rows) AS provider_drug_rows,
    SUM(total_claims) AS total_claims,
    ROUND(100.0 * SUM(total_claims) / MAX(tot.grand_claims), 2) AS claims_share_pct,
    ROUND(SUM(total_30day_fills), 1) AS total_30day_fills,
    CAST(SUM(total_drug_cost) AS DECIMAL(18,2)) AS total_drug_cost_usd,
    ROUND(100.0 * SUM(total_drug_cost) / MAX(tot.grand_cost), 2) AS spend_share_pct,
    CAST(ROUND(SUM(total_drug_cost) / NULLIF(SUM(total_30day_fills), 0), 2) AS DECIMAL(18,2)) AS avg_cost_per_30day_fill_usd,
    ROUND(
        100.0 * SUM(CASE WHEN brand_generic_proxy = 'Brand' THEN total_drug_cost ELSE 0 END)
        / NULLIF(SUM(total_drug_cost), 0),
        2
    ) AS brand_spend_share_pct,
    ROUND(
        100.0 * SUM(CASE WHEN brand_generic_proxy = 'Medical Device / Supply' THEN total_drug_cost ELSE 0 END)
        / NULLIF(SUM(total_drug_cost), 0),
        2
    ) AS device_spend_share_pct,
    ROUND(
        100.0 * SUM(CASE WHEN brand_generic_proxy = 'Generic' THEN total_claims ELSE 0 END)
        / NULLIF(SUM(total_claims), 0),
        2
    ) AS generic_claims_share_pct
FROM fact_2023_drug_summary
CROSS JOIN tot
GROUP BY COALESCE(atc_level_1_code, 'UNMAPPED'), atc_level_1_label
ORDER BY total_drug_cost_usd DESC;


-- @query_name: q08_who_atc_level2_therapeutic_leaders
-- @title: Top 20 WHO ATC Level 2 Therapeutic Subgroups by 2023 Spend
-- @description: Identifies dominant therapeutic classes (Diabetes A10, Antithrombotics B01, Oncology L01, etc.) with route-aware overrides.
WITH l2 AS (
    SELECT
        COALESCE(atc_level_2_code, 'UNMAPPED') AS atc_level_2_code,
        atc_level_2_label,
        ANY_VALUE(atc_level_1_label) AS atc_level_1_label,
        COUNT(*) AS distinct_drug_pairs,
        COUNT(DISTINCT generic_name_key) AS distinct_generics,
        SUM(total_claims) AS total_claims,
        ROUND(SUM(total_30day_fills), 1) AS total_30day_fills,
        CAST(SUM(total_drug_cost) AS DECIMAL(18,2)) AS total_drug_cost_usd,
        CAST(ROUND(SUM(total_drug_cost) / NULLIF(SUM(total_30day_fills), 0), 2) AS DECIMAL(18,2)) AS avg_cost_per_30day_fill_usd,
        ROUND(
            100.0 * SUM(CASE WHEN brand_generic_proxy = 'Brand' THEN total_drug_cost ELSE 0 END)
            / NULLIF(SUM(total_drug_cost), 0),
            2
        ) AS brand_spend_share_pct
    FROM fact_2023_drug_summary
    GROUP BY COALESCE(atc_level_2_code, 'UNMAPPED'), atc_level_2_label
),
top_rep AS (
    SELECT
        COALESCE(atc_level_2_code, 'UNMAPPED') AS atc_level_2_code,
        brand_name AS top_brand_in_class,
        CAST(total_drug_cost AS DECIMAL(18,2)) AS top_brand_cost,
        ROW_NUMBER() OVER (PARTITION BY COALESCE(atc_level_2_code, 'UNMAPPED') ORDER BY total_drug_cost DESC) AS rn
    FROM fact_2023_drug_summary
)
SELECT
    ROW_NUMBER() OVER (ORDER BY l2.total_drug_cost_usd DESC) AS rank_by_spend,
    l2.atc_level_2_code,
    l2.atc_level_2_label,
    l2.atc_level_1_label,
    l2.distinct_drug_pairs,
    l2.distinct_generics,
    l2.total_claims,
    l2.total_30day_fills,
    l2.total_drug_cost_usd,
    ROUND(100.0 * l2.total_drug_cost_usd / SUM(l2.total_drug_cost_usd) OVER (), 2) AS share_of_2023_spend_pct,
    l2.avg_cost_per_30day_fill_usd,
    l2.brand_spend_share_pct,
    tr.top_brand_in_class,
    tr.top_brand_cost
FROM l2
LEFT JOIN top_rep tr ON l2.atc_level_2_code = tr.atc_level_2_code AND tr.rn = 1
ORDER BY l2.total_drug_cost_usd DESC
LIMIT 20;


-- @query_name: q09_generic_competition_vs_single_source_pricing
-- @title: Multi-Manufacturer Generic Competition vs Single-Source Brand Pricing (2024 Official CMS)
-- @description: Uses 2024 is_overall = TRUE rows & 3-way product classification to evaluate manufacturer competition price compression.
WITH s24 AS (
    SELECT
        brand_name_clean,
        generic_name,
        brand_generic_proxy,
        manufacturer_count,
        CASE
            WHEN manufacturer_count = 1 THEN '1. Single-Source (1 Mftr)'
            WHEN manufacturer_count BETWEEN 2 AND 3 THEN '2. Limited Competition (2-3 Mftrs)'
            WHEN manufacturer_count BETWEEN 4 AND 9 THEN '3. Moderate Competition (4-9 Mftrs)'
            ELSE '4. Commodity Multi-Source (10+ Mftrs)'
        END AS competition_tier,
        total_spending_usd,
        total_claims,
        total_dosage_units,
        avg_spending_per_claim_usd,
        avg_spending_per_dosage_unit_weighted_usd
    FROM fact_drug_spending_2020_2024
    WHERE is_overall = TRUE AND year = 2024
)
SELECT
    competition_tier,
    brand_generic_proxy,
    COUNT(*) AS drug_count_2024,
    SUM(total_claims) AS total_claims_2024,
    ROUND(100.0 * SUM(total_claims) / SUM(SUM(total_claims)) OVER (), 2) AS share_of_2024_claims_pct,
    CAST(SUM(total_spending_usd) AS DECIMAL(18,2)) AS total_spending_2024_usd,
    ROUND(100.0 * SUM(total_spending_usd) / SUM(SUM(total_spending_usd)) OVER (), 2) AS share_of_2024_spend_pct,
    CAST(ROUND(SUM(total_spending_usd) / NULLIF(SUM(total_claims), 0), 2) AS DECIMAL(18,2)) AS weighted_avg_cost_per_claim_usd,
    ROUND(MEDIAN(avg_spending_per_claim_usd), 2) AS median_drug_cost_per_claim_usd,
    ROUND(MEDIAN(avg_spending_per_dosage_unit_weighted_usd), 4) AS median_cost_per_dosage_unit_usd
FROM s24
GROUP BY competition_tier, brand_generic_proxy
ORDER BY competition_tier, total_spending_2024_usd DESC;


-- @query_name: q10_cipla_indian_pharma_vs_innovators_2020_2024
-- @title: Cipla & Major Indian Generic Manufacturers vs Global Innovators (2020-2024)
-- @description: Strictly filters is_overall = FALSE; expands innovator & Sun NDC labeler matching with explicit NDC-labeler caveat.
WITH mfg_tagged AS (
    SELECT
        year,
        manufacturer_clean,
        brand_name_clean,
        total_spending_usd,
        total_claims,
        CASE
            WHEN LOWER(manufacturer_clean) LIKE '%cipla%' THEN 'Indian Generic - Cipla'
            WHEN LOWER(manufacturer_clean) LIKE '%aurobindo%' THEN 'Indian Generic - Aurobindo'
            WHEN LOWER(manufacturer_clean) LIKE '%dr.reddy%' OR LOWER(manufacturer_clean) LIKE '%dr. reddy%' THEN 'Indian Generic - Dr. Reddy''s'
            WHEN LOWER(manufacturer_clean) LIKE '%lupin%' THEN 'Indian Generic - Lupin'
            WHEN LOWER(manufacturer_clean) LIKE '%zydus%' THEN 'Indian Generic - Zydus'
            WHEN LOWER(manufacturer_clean) LIKE '%glenmark%' THEN 'Indian Generic - Glenmark'
            WHEN LOWER(manufacturer_clean) LIKE 'sun pharm%'
              OR LOWER(manufacturer_clean) LIKE 'ohm-sun%'
              OR LOWER(manufacturer_clean) LIKE 'dusa/sun%'
              OR LOWER(manufacturer_clean) LIKE 'ranbaxy%'
              OR LOWER(manufacturer_clean) LIKE 'caraco%'
              OR LOWER(manufacturer_clean) LIKE 'ohm labs%' THEN 'Indian Generic - Sun Pharma'
            WHEN LOWER(manufacturer_clean) LIKE '%torrent%' THEN 'Indian Generic - Torrent'
            WHEN LOWER(manufacturer_clean) LIKE '%unichem%' THEN 'Indian Generic - Unichem'
            WHEN LOWER(manufacturer_clean) LIKE '%camber%' THEN 'Indian Generic - Camber (Hetero)'
            WHEN LOWER(manufacturer_clean) LIKE '%granules%' THEN 'Indian Generic - Granules'
            WHEN LOWER(manufacturer_clean) LIKE '%biocon%' THEN 'Indian Generic - Biocon'
            WHEN manufacturer_clean IN ('BMS Primarycare', 'Celgene/BMS', 'BMS-Abraxis Bio', 'BMS/H2 Pharma L')
              OR LOWER(manufacturer_clean) LIKE 'bms/h2 pharma%' THEN 'Global Innovator - BMS/Celgene'
            WHEN manufacturer_clean = 'Novo Nordisk' THEN 'Global Innovator - Novo Nordisk'
            WHEN manufacturer_clean = 'Boehringer Ing.' THEN 'Global Innovator - Boehringer Ingelheim'
            WHEN manufacturer_clean = 'Eli Lilly & Co.' THEN 'Global Innovator - Eli Lilly'
            WHEN manufacturer_clean = 'Astrazeneca' THEN 'Global Innovator - AstraZeneca'
            WHEN manufacturer_clean IN ('Abbvie US LLC', 'Allergan Inc.', 'Actavis/Allerga', 'Forest/Allergan', 'Allergan/Botox', 'Durata/Allergan', 'Allergan/Abbvie')
                THEN 'Global Innovator - AbbVie/Allergan'
            WHEN manufacturer_clean IN ('Pfizer US Pharm', 'Hospira/Pfizer', 'Pfizer Labs.', 'Seagen/Pfizer', 'Wyeth/Pfizer', 'Biohaven/Pfizer', 'Array/Pfizer', 'Pharmacia-Upjhn', 'Wyeth-Prepr/Pfi', 'Pfizer/Baxter')
                THEN 'Global Innovator - Pfizer'
            WHEN manufacturer_clean IN ('Janssen Pharm.', 'Janssen Biotech', 'Janssen Product') THEN 'Global Innovator - Janssen (J&J)'
            WHEN manufacturer_clean = 'Merck Sharp & D' THEN 'Global Innovator - Merck'
            WHEN manufacturer_clean IN ('Gilead Sciences', 'Kite Pharma/Gil') THEN 'Global Innovator - Gilead'
            ELSE NULL
        END AS company_benchmark_group
    FROM fact_drug_spending_2020_2024
    WHERE is_overall = FALSE
),
agg AS (
    SELECT
        company_benchmark_group,
        SPLIT_PART(company_benchmark_group, ' - ', 1) AS cohort_type,
        COUNT(DISTINCT CASE WHEN year = 2024 THEN brand_name_clean END) AS active_drugs_2024,
        CAST(SUM(total_spending_usd) AS DECIMAL(18,2)) AS cumulative_spend_2020_2024_usd,
        SUM(total_claims) AS cumulative_claims_2020_2024,
        CAST(SUM(CASE WHEN year = 2020 THEN total_spending_usd ELSE 0 END) AS DECIMAL(18,2)) AS spend_2020_usd,
        CAST(SUM(CASE WHEN year = 2023 THEN total_spending_usd ELSE 0 END) AS DECIMAL(18,2)) AS spend_2023_usd,
        CAST(SUM(CASE WHEN year = 2024 THEN total_spending_usd ELSE 0 END) AS DECIMAL(18,2)) AS spend_2024_usd,
        SUM(CASE WHEN year = 2024 THEN total_claims ELSE 0 END) AS claims_2024,
        STRING_AGG(DISTINCT manufacturer_clean, '; ' ORDER BY manufacturer_clean) AS matched_ndc_labelers
    FROM mfg_tagged
    WHERE company_benchmark_group IS NOT NULL
    GROUP BY company_benchmark_group
)
SELECT
    cohort_type,
    company_benchmark_group,
    active_drugs_2024,
    cumulative_spend_2020_2024_usd,
    cumulative_claims_2020_2024,
    spend_2020_usd,
    spend_2023_usd,
    spend_2024_usd,
    claims_2024,
    ROUND(100.0 * (spend_2024_usd - spend_2020_usd) / NULLIF(spend_2020_usd, 0), 2) AS spend_growth_2020_2024_pct,
    CAST(ROUND(spend_2024_usd / NULLIF(claims_2024, 0), 2) AS DECIMAL(18,2)) AS avg_cost_per_claim_2024_usd,
    matched_ndc_labelers,
    'CMS Mftr_Name reflects NDC package labeler rather than ultimate M&A corporate parent; divested/co-marketed/unlisted labelers excluded unless matched.' AS ndc_labeler_caveat
FROM agg
ORDER BY cohort_type, spend_2024_usd DESC;
