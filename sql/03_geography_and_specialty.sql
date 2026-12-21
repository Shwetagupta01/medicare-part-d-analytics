-- ============================================================================
-- SQL FILE 03: GEOGRAPHY (50 STATES + DC VS TERRITORIES) & SPECIALTY ANALYTICS
-- Warehouse: data/processed/medicare_part_d_warehouse.duckdb
-- ============================================================================

-- @query_name: q11_state_50_plus_dc_per_capita_rankings
-- @title: 2023 State Spend & Per-Capita Rankings (50 US States + DC Only)
-- @description: Filters is_50_states_plus_dc = TRUE to rank states fairly; denominator is 2023 Census resident population (not Part D enrollees).
SELECT
    ROW_NUMBER() OVER (ORDER BY k.spend_per_capita_2023 DESC) AS rank_per_capita_spend,
    ROW_NUMBER() OVER (ORDER BY k.total_drug_cost DESC) AS rank_total_spend,
    k.state_code,
    k.state_name,
    k.census_region,
    k.population_2023,
    k.distinct_prescribers,
    k.prescribers_per_100k_pop,
    k.total_claims,
    k.total_30day_fills,
    CAST(k.total_drug_cost AS DECIMAL(18,2)) AS total_drug_cost_usd,
    ROUND(100.0 * k.total_drug_cost / SUM(k.total_drug_cost) OVER (), 2) AS pct_of_50dc_spend,
    k.spend_per_capita_2023 AS spend_per_capita_2023_usd,
    k.claims_per_capita_2023,
    k.fills_30day_per_capita_2023,
    k.avg_cost_per_claim AS avg_cost_per_claim_usd,
    k.avg_cost_per_30day_fill AS avg_cost_per_30day_fill_usd,
    k.brand_spend_share_pct,
    k.generic_claims_share_pct
FROM fact_2023_state_kpi k
WHERE k.is_50_states_plus_dc = TRUE
ORDER BY k.spend_per_capita_2023 DESC;


-- @query_name: q12_state_vs_territory_military_summary
-- @title: 2023 Geographic Partition Audit: 50 States+DC vs Territories, Military & Foreign
-- @description: Quantifies how all 62 CMS state/territory partitions roll up across geographic classifications.
SELECT
    k.state_group,
    COUNT(*) AS partition_count,
    STRING_AGG(k.state_code, ', ' ORDER BY k.total_drug_cost DESC) AS state_codes_included,
    SUM(k.provider_drug_rows) AS provider_drug_rows,
    SUM(k.distinct_prescribers) AS sum_distinct_prescribers,
    SUM(k.total_claims) AS total_claims,
    ROUND(100.0 * SUM(k.total_claims) / SUM(SUM(k.total_claims)) OVER (), 4) AS claims_share_pct,
    CAST(SUM(k.total_drug_cost) AS DECIMAL(18,2)) AS total_drug_cost_usd,
    ROUND(100.0 * SUM(k.total_drug_cost) / SUM(SUM(k.total_drug_cost)) OVER (), 4) AS spend_share_pct,
    CAST(ROUND(SUM(k.total_drug_cost) / NULLIF(SUM(k.total_claims), 0), 2) AS DECIMAL(18,2)) AS avg_cost_per_claim_usd,
    ROUND(100.0 * SUM(k.brand_cost) / NULLIF(SUM(k.total_drug_cost), 0), 2) AS brand_spend_share_pct
FROM fact_2023_state_kpi k
GROUP BY k.state_group
ORDER BY total_drug_cost_usd DESC;


-- @query_name: q13_top_25_specialties_spend_and_brand_mix
-- @title: Top 25 Prescriber Specialties by 2023 Total Spend & Brand Share
-- @description: Contrasts high-volume primary care specialties against high-cost specialty prescribing.
WITH tot AS (
    SELECT
        CAST(SUM(total_drug_cost) AS DECIMAL(18,2)) AS grand_cost,
        SUM(total_claims) AS grand_claims,
        SUM(distinct_prescribers) AS grand_npis
    FROM fact_2023_specialty_kpi
)
SELECT
    ROW_NUMBER() OVER (ORDER BY s.total_drug_cost DESC) AS spend_rank,
    ROW_NUMBER() OVER (ORDER BY s.total_claims DESC) AS claims_rank,
    s.specialty,
    s.distinct_prescribers,
    ROUND(100.0 * s.distinct_prescribers / tot.grand_npis, 2) AS pct_of_prescribers,
    s.distinct_drugs,
    s.total_claims,
    ROUND(100.0 * s.total_claims / tot.grand_claims, 2) AS pct_of_claims,
    s.total_30day_fills,
    CAST(s.total_drug_cost AS DECIMAL(18,2)) AS total_drug_cost_usd,
    ROUND(100.0 * s.total_drug_cost / tot.grand_cost, 2) AS pct_of_spend,
    s.cost_per_prescriber AS cost_per_prescriber_usd,
    s.claims_per_prescriber,
    s.avg_cost_per_claim AS avg_cost_per_claim_usd,
    s.avg_cost_per_30day_fill AS avg_cost_per_30day_fill_usd,
    s.brand_share_pct,
    s.generic_claims_share_pct
FROM fact_2023_specialty_kpi s
CROSS JOIN tot
ORDER BY s.total_drug_cost DESC
LIMIT 25;


-- @query_name: q14_specialty_drug_concentration_top
-- @title: Top 3 Dominant Drugs within the Top 15 Specialties by 2023 Spend
-- @description: Shows therapeutic drug concentration inside major Medicare Part D prescribing specialties.
SELECT
    specialty_spend_rank,
    specialty,
    rank_by_spend_in_specialty,
    brand_name,
    generic_name,
    brand_generic_proxy,
    COALESCE(atc_level_2_name, 'Unmapped Drug / Combination') AS atc_level_2_name,
    distinct_prescribers,
    total_claims,
    total_30day_fills,
    CAST(total_drug_cost AS DECIMAL(18,2)) AS total_drug_cost_usd,
    pct_of_specialty_cost,
    pct_of_specialty_claims,
    avg_cost_per_30day_fill AS avg_cost_per_30day_fill_usd
FROM fact_2023_specialty_drug_all
WHERE specialty_spend_rank <= 15
  AND rank_by_spend_in_specialty <= 3
ORDER BY specialty_spend_rank, rank_by_spend_in_specialty;


-- @query_name: q15_cross_specialty_shared_drug_cost_comparison
-- @title: Cross-Specialty Prescribing & Cost-per-30-Day-Fill Comparison for Blockbuster Drugs
-- @description: Compares specialty share and avg cost per 30-day fill across top specialties prescribing flagship drugs.
WITH target_drugs AS (
    SELECT
        brand_name,
        generic_name,
        specialty,
        distinct_prescribers,
        total_claims,
        total_30day_fills,
        CAST(total_drug_cost AS DECIMAL(18,2)) AS total_drug_cost,
        avg_cost_per_claim,
        avg_cost_per_30day_fill,
        CAST(SUM(total_drug_cost) OVER (PARTITION BY brand_name) AS DECIMAL(18,2)) AS drug_total_cost,
        ROW_NUMBER() OVER (PARTITION BY brand_name ORDER BY total_drug_cost DESC) AS spec_rank_for_drug
    FROM fact_2023_specialty_drug_all
    WHERE brand_name IN (
        'Eliquis',
        'Ozempic',
        'Jardiance',
        'Entresto',
        'Trelegy Ellipta',
        'Humira(Cf) Pen',
        'Dupixent Pen'
    )
)
SELECT
    brand_name,
    generic_name,
    spec_rank_for_drug,
    specialty,
    distinct_prescribers,
    total_claims,
    total_30day_fills,
    total_drug_cost AS total_drug_cost_usd,
    ROUND(100.0 * total_drug_cost / NULLIF(drug_total_cost, 0), 2) AS pct_of_drug_2023_spend,
    avg_cost_per_claim AS avg_cost_per_claim_usd,
    avg_cost_per_30day_fill AS avg_cost_per_30day_fill_usd
FROM target_drugs
WHERE spec_rank_for_drug <= 6
ORDER BY drug_total_cost DESC, spec_rank_for_drug;
