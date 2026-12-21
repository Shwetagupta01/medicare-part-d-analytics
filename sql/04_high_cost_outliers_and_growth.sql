-- ============================================================================
-- SQL FILE 04: CTEs, WINDOW FUNCTIONS, PARETO, CAGR GROWTH & OUTLIER AUDIT
-- Warehouse: data/processed/medicare_part_d_warehouse.duckdb
-- ============================================================================

-- @query_name: q16_pareto_cumulative_spend_concentration_2023
-- @title: Pareto Cumulative Spend Concentration Curve Across 2023 Drugs
-- @description: Uses window cumulative sums & DENSE_RANK to quantify top-drug concentration (Top 10/50/100/250/500).
WITH ordered_drugs AS (
    SELECT
        ROW_NUMBER() OVER (ORDER BY total_drug_cost DESC, total_claims DESC) AS spend_rank,
        DENSE_RANK() OVER (ORDER BY total_drug_cost DESC) AS spend_dense_rank,
        brand_name,
        generic_name,
        brand_generic_proxy,
        atc_level_1_label,
        total_claims,
        CAST(total_drug_cost AS DECIMAL(18,2)) AS total_drug_cost,
        CAST(SUM(total_drug_cost) OVER () AS DECIMAL(18,2)) AS grand_total_spend,
        SUM(total_claims) OVER () AS grand_total_claims,
        COUNT(*) OVER () AS total_drug_pairs,
        CAST(SUM(total_drug_cost) OVER (
            ORDER BY total_drug_cost DESC, total_claims DESC
            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
        ) AS DECIMAL(18,2)) AS cumulative_spend_usd,
        SUM(total_claims) OVER (
            ORDER BY total_drug_cost DESC, total_claims DESC
            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
        ) AS cumulative_claims
    FROM fact_2023_drug_summary
),
milestones AS (
    SELECT
        'MILESTONE_THRESHOLD' AS row_type,
        spend_rank AS milestone_rank,
        'Top ' || CAST(spend_rank AS VARCHAR) || ' Drugs (' ||
        CAST(ROUND(100.0 * spend_rank / total_drug_pairs, 2) AS VARCHAR) || '% of drugs)' AS drug_or_milestone,
        NULL AS generic_name,
        NULL AS brand_generic_proxy,
        NULL AS atc_level_1_label,
        total_drug_cost AS marginal_drug_spend_usd,
        cumulative_spend_usd,
        ROUND(100.0 * cumulative_spend_usd / grand_total_spend, 2) AS cumulative_spend_pct,
        ROUND(100.0 * cumulative_claims / grand_total_claims, 2) AS cumulative_claims_pct
    FROM ordered_drugs
    WHERE spend_rank IN (1, 10, 25, 50, 100, 250, 500, 1000, 3144)
       OR spend_rank = total_drug_pairs
),
top25_detail AS (
    SELECT
        'TOP_25_DRUG' AS row_type,
        spend_rank AS milestone_rank,
        brand_name AS drug_or_milestone,
        generic_name,
        brand_generic_proxy,
        atc_level_1_label,
        total_drug_cost AS marginal_drug_spend_usd,
        cumulative_spend_usd,
        ROUND(100.0 * cumulative_spend_usd / grand_total_spend, 2) AS cumulative_spend_pct,
        ROUND(100.0 * cumulative_claims / grand_total_claims, 2) AS cumulative_claims_pct
    FROM ordered_drugs
    WHERE spend_rank <= 25
)
SELECT * FROM milestones
UNION ALL
SELECT * FROM top25_detail
ORDER BY row_type, milestone_rank;


-- @query_name: q17_glp1_and_2020_2024_spend_growth_leaders
-- @title: 2020-2024 Dollar Growth & CAGR Leaders (GLP-1s, SGLT2s, Specialty Biologics)
-- @description: Groups by brand_name_clean (stripping trailing *) while retaining multiple_routes boolean and route-aware ATCs.
WITH annual_series AS (
    SELECT
        f.brand_name_clean,
        f.brand_name_key,
        f.generic_name,
        f.generic_name_key,
        f.year,
        f.multiple_routes,
        f.total_spending_usd,
        f.total_claims,
        LAG(f.total_spending_usd) OVER (
            PARTITION BY f.brand_name_clean, f.generic_name
            ORDER BY f.year
        ) AS prev_year_spend
    FROM fact_drug_spending_2020_2024 f
    WHERE f.is_overall = TRUE
),
pivoted AS (
    SELECT
        a.brand_name_clean,
        a.brand_name_key,
        a.generic_name,
        a.generic_name_key,
        BOOL_OR(a.multiple_routes) AS multiple_routes,
        CAST(MAX(CASE WHEN a.year = 2020 THEN a.total_spending_usd END) AS DECIMAL(18,2)) AS spend_2020_usd,
        CAST(MAX(CASE WHEN a.year = 2023 THEN a.total_spending_usd END) AS DECIMAL(18,2)) AS spend_2023_usd,
        CAST(MAX(CASE WHEN a.year = 2024 THEN a.total_spending_usd END) AS DECIMAL(18,2)) AS spend_2024_usd,
        MAX(CASE WHEN a.year = 2024 THEN a.total_claims END) AS claims_2024,
        CAST(MAX(CASE WHEN a.year = 2024 THEN a.prev_year_spend END) AS DECIMAL(18,2)) AS spend_2023_lag_check
    FROM annual_series a
    GROUP BY a.brand_name_clean, a.brand_name_key, a.generic_name, a.generic_name_key
)
SELECT
    RANK() OVER (ORDER BY (p.spend_2024_usd - COALESCE(p.spend_2020_usd, 0)) DESC) AS rank_4yr_dollar_growth,
    DENSE_RANK() OVER (ORDER BY p.spend_2024_usd DESC) AS rank_2024_total_spend,
    p.brand_name_clean AS brand_name,
    p.multiple_routes,
    p.generic_name,
    CASE
        WHEN LOWER(p.generic_name) IN ('semaglutide', 'tirzepatide', 'dulaglutide', 'liraglutide')
            THEN 'GLP-1 / GIP Receptor Agonist'
        ELSE COALESCE(br.atc_level_2_name, d.atc_level_2_label, 'Unmapped Drug / Combination')
    END AS therapy_spotlight,
    p.spend_2020_usd,
    p.spend_2023_usd,
    p.spend_2024_usd,
    p.claims_2024,
    CAST(p.spend_2024_usd - COALESCE(p.spend_2020_usd, 0) AS DECIMAL(18,2)) AS dollar_growth_2020_2024_usd,
    CAST(p.spend_2024_usd - COALESCE(p.spend_2023_usd, 0) AS DECIMAL(18,2)) AS yoy_dollar_growth_23_24_usd,
    ROUND(
        100.0 * (p.spend_2024_usd - p.spend_2023_usd) / NULLIF(p.spend_2023_usd, 0),
        2
    ) AS yoy_spend_growth_23_24_pct,
    ROUND(
        CASE
            WHEN p.spend_2020_usd > 0 AND p.spend_2024_usd > 0
                THEN (POWER(CAST(p.spend_2024_usd AS DOUBLE) / CAST(p.spend_2020_usd AS DOUBLE), 0.25) - 1.0) * 100.0
            ELSE NULL
        END,
        2
    ) AS spend_4yr_cagr_2020_2024_pct,
    ROUND(w.cagr_avg_spnd_per_dsg_unt_20_24 * 100.0, 2) AS cms_unit_price_cagr_20_24_pct
FROM pivoted p
LEFT JOIN dim_drug_atc d ON p.generic_name_key = d.generic_name_key
LEFT JOIN ref_atc_brand_route_overrides br
    ON p.generic_name_key = br.generic_name_key
   AND p.brand_name_key = br.brand_name_key
LEFT JOIN drug_spending_wide_2020_2024 w
    ON p.brand_name_clean = w.brand_name_clean
   AND p.generic_name = w.generic_name
   AND w.is_overall = TRUE
WHERE p.spend_2024_usd >= 100000000
ORDER BY dollar_growth_2020_2024_usd DESC
LIMIT 30;


-- @query_name: q18_unit_price_cagr_outliers_2020_2024
-- @title: Clean Unit-Price Inflation Leaders vs Flagged/EUA Anomalies (2020-2024)
-- @description: Separates clean unit-price leaders (outlier_flag_2024=0, multiple_routes=FALSE, excl. EUA commercialization) from flagged anomalies.
WITH base AS (
    SELECT
        brand_name_clean AS brand_name,
        generic_name,
        brand_generic_proxy,
        multiple_routes,
        manufacturer_count,
        CAST(tot_spndng_2024 AS DECIMAL(18,2)) AS spend_2024_usd,
        tot_clms_2024 AS claims_2024,
        ROUND(avg_spnd_per_dsg_unt_wghtd_2020, 4) AS unit_cost_2020_usd,
        ROUND(avg_spnd_per_dsg_unt_wghtd_2023, 4) AS unit_cost_2023_usd,
        ROUND(avg_spnd_per_dsg_unt_wghtd_2024, 4) AS unit_cost_2024_usd,
        ROUND(chg_avg_spnd_per_dsg_unt_23_24 * 100.0, 2) AS unit_cost_yoy_chg_23_24_pct,
        ROUND(cagr_avg_spnd_per_dsg_unt_20_24 * 100.0, 2) AS unit_cost_4yr_cagr_20_24_pct,
        COALESCE(outlier_flag_2024, 0) AS outlier_flag_2024,
        (
            COALESCE(outlier_flag_2024, 0) = 1
            OR multiple_routes = TRUE
            OR LOWER(brand_name_clean) LIKE '%(eua)%'
        ) AS is_flagged_or_eua_anomaly,
        CASE
            WHEN LOWER(brand_name_clean) LIKE '%(eua)%' THEN 'EUA Commercialization Transition'
            WHEN COALESCE(outlier_flag_2024, 0) = 1 AND multiple_routes = TRUE THEN 'CMS Outlier Flag 2024 + Multiple Routes (*)'
            WHEN COALESCE(outlier_flag_2024, 0) = 1 THEN 'CMS Outlier Flag 2024'
            WHEN multiple_routes = TRUE THEN 'Multiple Routes (*)'
            ELSE NULL
        END AS anomaly_exclusion_reason
    FROM drug_spending_wide_2020_2024
    WHERE is_overall = TRUE
      AND tot_clms_2024 >= 1000
      AND tot_spndng_2024 >= 1000000
      AND cagr_avg_spnd_per_dsg_unt_20_24 IS NOT NULL
),
clean_leaders AS (
    SELECT
        '1_CLEAN_UNIT_PRICE_LEADERS' AS section,
        RANK() OVER (ORDER BY unit_cost_4yr_cagr_20_24_pct DESC) AS rank_in_section,
        DENSE_RANK() OVER (ORDER BY unit_cost_yoy_chg_23_24_pct DESC) AS rank_yoy_23_24_spike,
        brand_name,
        generic_name,
        brand_generic_proxy,
        multiple_routes,
        manufacturer_count,
        spend_2024_usd,
        claims_2024,
        unit_cost_2020_usd,
        unit_cost_2023_usd,
        unit_cost_2024_usd,
        unit_cost_yoy_chg_23_24_pct,
        unit_cost_4yr_cagr_20_24_pct,
        outlier_flag_2024,
        anomaly_exclusion_reason
    FROM base
    WHERE NOT is_flagged_or_eua_anomaly
    ORDER BY unit_cost_4yr_cagr_20_24_pct DESC
    LIMIT 25
),
flagged_anomalies AS (
    SELECT
        '2_FLAGGED_OR_EUA_ANOMALIES' AS section,
        RANK() OVER (ORDER BY unit_cost_4yr_cagr_20_24_pct DESC) AS rank_in_section,
        DENSE_RANK() OVER (ORDER BY unit_cost_yoy_chg_23_24_pct DESC) AS rank_yoy_23_24_spike,
        brand_name,
        generic_name,
        brand_generic_proxy,
        multiple_routes,
        manufacturer_count,
        spend_2024_usd,
        claims_2024,
        unit_cost_2020_usd,
        unit_cost_2023_usd,
        unit_cost_2024_usd,
        unit_cost_yoy_chg_23_24_pct,
        unit_cost_4yr_cagr_20_24_pct,
        outlier_flag_2024,
        anomaly_exclusion_reason
    FROM base
    WHERE is_flagged_or_eua_anomaly
    ORDER BY unit_cost_4yr_cagr_20_24_pct DESC
    LIMIT 15
)
SELECT * FROM clean_leaders
UNION ALL
SELECT * FROM flagged_anomalies
ORDER BY section, rank_in_section;


-- @query_name: q19_high_cost_low_volume_specialty_quadrant
-- @title: High-Cost Low-Volume Ultra-Specialty Quadrant Analysis (2023)
-- @description: Segments >=$10M drugs by median fills & fill cost; uses explicit separate drug_count & prescriber_count columns.
WITH major_drugs AS (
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
        avg_cost_per_30day_fill
    FROM fact_2023_drug_summary
    WHERE total_drug_cost >= 10000000
),
thresholds AS (
    SELECT
        PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY total_30day_fills) AS median_fills,
        PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY avg_cost_per_30day_fill) AS median_cost_per_fill
    FROM major_drugs
),
quads AS (
    SELECT
        m.*,
        t.median_fills,
        t.median_cost_per_fill,
        CASE
            WHEN m.avg_cost_per_30day_fill >= t.median_cost_per_fill AND m.total_30day_fills < t.median_fills
                THEN '1. High Cost-per-Fill / Low Volume (Ultra-Specialty)'
            WHEN m.avg_cost_per_30day_fill >= t.median_cost_per_fill AND m.total_30day_fills >= t.median_fills
                THEN '2. High Cost-per-Fill / High Volume (Blockbuster)'
            WHEN m.avg_cost_per_30day_fill < t.median_cost_per_fill AND m.total_30day_fills >= t.median_fills
                THEN '3. Low Cost-per-Fill / High Volume (Workhorse)'
            ELSE '4. Lower Cost-per-Fill / Lower Volume (Niche)'
        END AS quadrant
    FROM major_drugs m
    CROSS JOIN thresholds t
),
quad_summary AS (
    SELECT
        'QUADRANT_SUMMARY' AS row_type,
        quadrant,
        NULL AS brand_name,
        NULL AS generic_name,
        NULL AS atc_level_2_label,
        COUNT(*) AS drug_count,
        NULL::BIGINT AS prescriber_count,
        SUM(total_claims) AS total_claims,
        ROUND(SUM(total_30day_fills), 1) AS total_30day_fills,
        CAST(SUM(total_drug_cost) AS DECIMAL(18,2)) AS total_drug_cost_usd,
        ROUND(100.0 * SUM(total_drug_cost) / SUM(SUM(total_drug_cost)) OVER (), 2) AS pct_of_major_spend,
        ROUND(MEDIAN(avg_cost_per_30day_fill), 2) AS avg_or_median_cost_per_30d_fill_usd
    FROM quads
    GROUP BY quadrant
),
top_ultra AS (
    SELECT
        'TOP_ULTRA_SPECIALTY' AS row_type,
        quadrant,
        brand_name,
        generic_name,
        atc_level_2_label,
        NULL::BIGINT AS drug_count,
        distinct_prescribers AS prescriber_count,
        total_claims,
        total_30day_fills,
        total_drug_cost AS total_drug_cost_usd,
        ROUND(100.0 * total_drug_cost / (SELECT SUM(total_drug_cost) FROM quads), 3) AS pct_of_major_spend,
        avg_cost_per_30day_fill AS avg_or_median_cost_per_30d_fill_usd
    FROM quads
    WHERE quadrant = '1. High Cost-per-Fill / Low Volume (Ultra-Specialty)'
    ORDER BY avg_cost_per_30day_fill DESC
    LIMIT 25
)
SELECT * FROM quad_summary
UNION ALL
SELECT * FROM top_ultra
ORDER BY row_type, avg_or_median_cost_per_30d_fill_usd DESC;


-- @query_name: q20_cms_outlier_flag_audit_2020_2024
-- @title: CMS Outlier_Flag & Multiple-Route (*) Longitudinal Audit (2020-2024)
-- @description: Displays brand_name_clean (removing trailing *) while keeping multiple_routes boolean; uses DECIMAL(18,2).
WITH yearly_audit AS (
    SELECT
        '1_YEARLY_SUMMARY' AS section,
        CAST(year AS VARCHAR) AS year_or_drug,
        NULL AS generic_name,
        NULL AS manufacturer_count,
        NULL::BOOLEAN AS multiple_routes,
        COUNT(*) AS total_overall_drugs,
        SUM(CASE WHEN outlier_flag = 1 THEN 1 ELSE 0 END) AS outlier_flagged_drugs,
        SUM(CASE WHEN outlier_flag IS NULL THEN 1 ELSE 0 END) AS outlier_null_drugs,
        ROUND(100.0 * SUM(CASE WHEN outlier_flag = 1 THEN 1 ELSE 0 END) / COUNT(*), 2) AS outlier_drug_pct,
        CAST(SUM(CASE WHEN outlier_flag = 1 THEN total_spending_usd ELSE 0 END) AS DECIMAL(18,2)) AS outlier_spend_usd,
        ROUND(100.0 * SUM(CASE WHEN outlier_flag = 1 THEN total_spending_usd ELSE 0 END) / SUM(total_spending_usd), 2) AS outlier_spend_pct,
        CAST(SUM(CASE WHEN multiple_routes THEN total_spending_usd ELSE 0 END) AS DECIMAL(18,2)) AS multiple_routes_spend_usd,
        CAST(ROUND(SUM(CASE WHEN outlier_flag = 1 THEN total_spending_usd ELSE 0 END) / NULLIF(SUM(CASE WHEN outlier_flag = 1 THEN total_claims ELSE 0 END), 0), 2) AS DECIMAL(18,2)) AS outlier_avg_cost_per_claim_usd
    FROM fact_drug_spending_2020_2024
    WHERE is_overall = TRUE
    GROUP BY year
),
top_2024_outliers AS (
    SELECT
        '2_TOP_2024_OUTLIER_DRUG' AS section,
        brand_name_clean AS year_or_drug,
        generic_name,
        manufacturer_count,
        multiple_routes,
        1 AS total_overall_drugs,
        1 AS outlier_flagged_drugs,
        0 AS outlier_null_drugs,
        NULL AS outlier_drug_pct,
        CAST(total_spending_usd AS DECIMAL(18,2)) AS outlier_spend_usd,
        ROUND(100.0 * total_spending_usd / (SELECT SUM(total_spending_usd) FROM fact_drug_spending_2020_2024 WHERE is_overall = TRUE AND year = 2024), 4) AS outlier_spend_pct,
        NULL::DECIMAL(18,2) AS multiple_routes_spend_usd,
        CAST(ROUND(avg_spending_per_claim_usd, 2) AS DECIMAL(18,2)) AS outlier_avg_cost_per_claim_usd
    FROM fact_drug_spending_2020_2024
    WHERE is_overall = TRUE
      AND year = 2024
      AND outlier_flag = 1
    ORDER BY total_spending_usd DESC
    LIMIT 15
)
SELECT * FROM yearly_audit
UNION ALL
SELECT * FROM top_2024_outliers
ORDER BY
    section,
    CASE WHEN section = '1_YEARLY_SUMMARY' THEN year_or_drug ELSE '' END ASC,
    outlier_spend_usd DESC;
