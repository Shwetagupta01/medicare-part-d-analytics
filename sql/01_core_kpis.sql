-- ============================================================================
-- SQL FILE 01: CORE EXECUTIVE KPIs, PRIVACY SUPPRESSION & RECONCILIATION
-- Warehouse: data/processed/medicare_part_d_warehouse.duckdb
-- ============================================================================

-- @query_name: q01_executive_kpis_2023
-- @title: 2023 Medicare Part D Prescriber Executive KPIs
-- @description: Overall 2023 utilization, gross spend (DECIMAL(18,2)), prescribers, and CMS privacy suppression counts.
SELECT
    2023 AS data_year,
    COUNT(*) AS total_provider_drug_rows,
    COUNT(DISTINCT prescriber_npi) AS distinct_prescribers,
    COUNT(DISTINCT state_code) AS distinct_states_territories,
    COUNT(DISTINCT specialty) AS distinct_specialties_incl_unspec,
    COUNT(DISTINCT brand_name) AS distinct_brand_names,
    COUNT(DISTINCT generic_name_key) AS distinct_generic_molecules,
    SUM(total_claims) AS total_claims,
    ROUND(SUM(total_30day_fills), 1) AS total_30day_fills,
    SUM(total_days_supply) AS total_days_supply,
    CAST(SUM(total_drug_cost) AS DECIMAL(18,2)) AS total_drug_cost_usd,
    CAST(ROUND(SUM(total_drug_cost) / NULLIF(SUM(total_claims), 0), 2) AS DECIMAL(18,2)) AS avg_cost_per_claim_usd,
    CAST(ROUND(SUM(total_drug_cost) / NULLIF(SUM(total_30day_fills), 0), 2) AS DECIMAL(18,2)) AS avg_cost_per_30day_fill_usd,
    ROUND(SUM(total_days_supply) * 1.0 / NULLIF(SUM(total_claims), 0), 2) AS avg_days_supply_per_claim,
    SUM(CASE WHEN is_bene_suppressed THEN 1 ELSE 0 END) AS suppressed_beneficiary_rows,
    ROUND(100.0 * SUM(CASE WHEN is_bene_suppressed THEN 1 ELSE 0 END) / COUNT(*), 2) AS suppressed_beneficiary_row_pct,
    MIN(total_claims) AS min_claims_per_row_cms_rule
FROM v_prescribers_2023_clean;


-- @query_name: q02_spending_trend_2020_2024
-- @title: 5-Year Medicare Part D Spending Trend (2020-2024, Official Drug Summary)
-- @description: Strictly filters is_overall = TRUE to prevent double-counting manufacturer rows; uses DECIMAL(18,2).
WITH yearly AS (
    SELECT
        year,
        COUNT(*) AS reported_drugs,
        COUNT(DISTINCT generic_name_key) AS distinct_generic_molecules,
        SUM(total_claims) AS total_claims,
        ROUND(SUM(total_dosage_units), 0) AS total_dosage_units,
        CAST(SUM(total_spending_usd) AS DECIMAL(18,2)) AS total_spending_usd,
        SUM(CASE WHEN multiple_routes THEN 1 ELSE 0 END) AS multiple_route_drugs,
        SUM(CASE WHEN outlier_flag = 1 THEN 1 ELSE 0 END) AS outlier_flagged_drugs,
        SUM(CASE WHEN is_bene_suppressed THEN 1 ELSE 0 END) AS suppressed_beneficiary_drugs
    FROM fact_drug_spending_2020_2024
    WHERE is_overall = TRUE
    GROUP BY year
)
SELECT
    year,
    reported_drugs,
    distinct_generic_molecules,
    total_claims,
    total_dosage_units,
    total_spending_usd,
    CAST(ROUND(total_spending_usd / NULLIF(total_claims, 0), 2) AS DECIMAL(18,2)) AS weighted_avg_cost_per_claim_usd,
    LAG(total_spending_usd) OVER (ORDER BY year) AS prior_year_spending_usd,
    ROUND(
        100.0 * (total_spending_usd - LAG(total_spending_usd) OVER (ORDER BY year))
        / NULLIF(LAG(total_spending_usd) OVER (ORDER BY year), 0),
        2
    ) AS yoy_spending_growth_pct,
    ROUND(
        100.0 * (total_claims - LAG(total_claims) OVER (ORDER BY year))
        / NULLIF(LAG(total_claims) OVER (ORDER BY year), 0),
        2
    ) AS yoy_claims_growth_pct,
    multiple_route_drugs,
    outlier_flagged_drugs,
    suppressed_beneficiary_drugs
FROM yearly
ORDER BY year;


-- @query_name: q03_cms_suppression_and_reconciliation
-- @title: CMS Privacy Suppression Impact & 2023 Cross-Dataset Reconciliation
-- @description: Quantifies <11 claim provider-drug omission gap and <11 beneficiary suppression across claim tiers.
WITH p23 AS (
    SELECT
        CASE
            WHEN total_claims BETWEEN 11 AND 20 THEN '1. Low Volume (11-20 claims)'
            WHEN total_claims BETWEEN 21 AND 50 THEN '2. Moderate-Low (21-50 claims)'
            WHEN total_claims BETWEEN 51 AND 150 THEN '3. Mid Volume (51-150 claims)'
            ELSE '4. High Volume (>150 claims)'
        END AS claim_volume_tier,
        COUNT(*) AS provider_drug_rows,
        SUM(CASE WHEN is_bene_suppressed THEN 1 ELSE 0 END) AS suppressed_bene_rows,
        SUM(total_claims) AS total_claims,
        CAST(SUM(total_drug_cost) AS DECIMAL(18,2)) AS total_drug_cost_usd
    FROM v_prescribers_2023_clean
    GROUP BY 1
),
reconcile AS (
    SELECT
        '0. 2023 Overall Reconciliation (Provider-and-Drug vs Drug Summary)' AS claim_volume_tier,
        (SELECT SUM(rows) FROM fact_2023_drug_summary) AS provider_drug_rows,
        (SELECT SUM(suppressed_bene_rows) FROM fact_2023_drug_summary) AS suppressed_bene_rows,
        (SELECT SUM(total_claims) FROM fact_2023_drug_summary) AS total_claims,
        (SELECT CAST(SUM(total_drug_cost) AS DECIMAL(18,2)) FROM fact_2023_drug_summary) AS total_drug_cost_usd,
        (SELECT SUM(total_claims) FROM fact_drug_spending_2020_2024 WHERE is_overall = TRUE AND year = 2023) AS official_cms_2023_claims,
        (SELECT CAST(SUM(total_spending_usd) AS DECIMAL(18,2)) FROM fact_drug_spending_2020_2024 WHERE is_overall = TRUE AND year = 2023) AS official_cms_2023_spend_usd
)
SELECT
    claim_volume_tier,
    provider_drug_rows,
    suppressed_bene_rows,
    ROUND(100.0 * suppressed_bene_rows / NULLIF(provider_drug_rows, 0), 2) AS suppressed_bene_row_pct,
    total_claims,
    total_drug_cost_usd,
    official_cms_2023_claims,
    official_cms_2023_spend_usd,
    ROUND(100.0 * total_claims / NULLIF(official_cms_2023_claims, 0), 2) AS claims_coverage_pct,
    ROUND(100.0 * total_drug_cost_usd / NULLIF(official_cms_2023_spend_usd, 0), 2) AS spend_coverage_pct
FROM reconcile
UNION ALL
SELECT
    claim_volume_tier,
    provider_drug_rows,
    suppressed_bene_rows,
    ROUND(100.0 * suppressed_bene_rows / NULLIF(provider_drug_rows, 0), 2) AS suppressed_bene_row_pct,
    total_claims,
    total_drug_cost_usd,
    NULL AS official_cms_2023_claims,
    NULL AS official_cms_2023_spend_usd,
    ROUND(100.0 * total_claims / SUM(total_claims) OVER (), 2) AS claims_coverage_pct,
    ROUND(100.0 * total_drug_cost_usd / SUM(total_drug_cost_usd) OVER (), 2) AS spend_coverage_pct
FROM p23
ORDER BY claim_volume_tier;


-- @query_name: q04_brand_vs_generic_proxy_breakdown
-- @title: 2023 3-Way Brand vs Generic vs Medical Device / Supply Breakdown
-- @description: Uses salt/release-normalized 3-way classifier isolating Medical Devices/Supplies before Brand/Generic matching.
WITH tot AS (
    SELECT
        SUM(total_claims) AS grand_claims,
        SUM(total_30day_fills) AS grand_fills,
        CAST(SUM(total_drug_cost) AS DECIMAL(18,2)) AS grand_cost
    FROM fact_2023_drug_summary
)
SELECT
    brand_generic_proxy,
    brand_generic_rule_detail,
    COUNT(*) AS distinct_brand_generic_pairs,
    SUM(rows) AS provider_drug_rows,
    SUM(total_claims) AS total_claims,
    ROUND(100.0 * SUM(total_claims) / MAX(tot.grand_claims), 2) AS claims_share_pct,
    ROUND(SUM(total_30day_fills), 1) AS total_30day_fills,
    ROUND(100.0 * SUM(total_30day_fills) / MAX(tot.grand_fills), 2) AS fills_30day_share_pct,
    CAST(SUM(total_drug_cost) AS DECIMAL(18,2)) AS total_drug_cost_usd,
    ROUND(100.0 * SUM(total_drug_cost) / MAX(tot.grand_cost), 2) AS spend_share_pct,
    CAST(ROUND(SUM(total_drug_cost) / NULLIF(SUM(total_claims), 0), 2) AS DECIMAL(18,2)) AS avg_cost_per_claim_usd,
    CAST(ROUND(SUM(total_drug_cost) / NULLIF(SUM(total_30day_fills), 0), 2) AS DECIMAL(18,2)) AS avg_cost_per_30day_fill_usd
FROM fact_2023_drug_summary
CROSS JOIN tot
GROUP BY brand_generic_proxy, brand_generic_rule_detail
ORDER BY total_drug_cost_usd DESC;


-- @query_name: q05_atc_enrichment_coverage_audit
-- @title: WHO ATC Enrichment Coverage, Medical Devices & Top Unmapped Drugs (2023)
-- @description: Separates WHO ATC-matched drugs, Medical Device/Supply non-drug items, and remaining unmapped drugs/combos.
WITH summary_cov AS (
    SELECT
        CASE
            WHEN atc_matched_flag THEN '1. Matched to WHO ATC (RxNav + Clinical Overrides)'
            WHEN brand_generic_proxy = 'Medical Device / Supply' THEN '2. Medical Device / Supply (Non-Drug)'
            ELSE '3. Unmatched Drugs / Biologics / Combos'
        END AS cohort_or_item,
        'SUMMARY' AS row_type,
        COUNT(*) AS distinct_drug_pairs,
        COUNT(DISTINCT generic_name_key) AS distinct_generics,
        SUM(rows) AS provider_drug_rows,
        SUM(total_claims) AS total_claims,
        ROUND(100.0 * SUM(total_claims) / SUM(SUM(total_claims)) OVER (), 2) AS share_of_2023_claims_pct,
        CAST(SUM(total_drug_cost) AS DECIMAL(18,2)) AS total_drug_cost_usd,
        ROUND(100.0 * SUM(total_drug_cost) / SUM(SUM(total_drug_cost)) OVER (), 2) AS share_of_2023_spend_pct
    FROM fact_2023_drug_summary
    GROUP BY 1
),
top_unmapped AS (
    SELECT
        'Unmapped Top Drug: ' || brand_name || ' (' || generic_name || ')' AS cohort_or_item,
        'TOP_UNMAPPED_DETAIL' AS row_type,
        1 AS distinct_drug_pairs,
        1 AS distinct_generics,
        rows AS provider_drug_rows,
        total_claims,
        ROUND(100.0 * total_claims / (SELECT SUM(total_claims) FROM fact_2023_drug_summary), 4) AS share_of_2023_claims_pct,
        CAST(total_drug_cost AS DECIMAL(18,2)) AS total_drug_cost_usd,
        ROUND(100.0 * total_drug_cost / (SELECT SUM(total_drug_cost) FROM fact_2023_drug_summary), 4) AS share_of_2023_spend_pct
    FROM fact_2023_drug_summary
    WHERE NOT atc_matched_flag
      AND brand_generic_proxy <> 'Medical Device / Supply'
    ORDER BY total_drug_cost DESC
    LIMIT 15
)
SELECT * FROM summary_cov
UNION ALL
SELECT * FROM top_unmapped
ORDER BY row_type, total_drug_cost_usd DESC;
