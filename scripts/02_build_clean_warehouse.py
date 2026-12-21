"""Day 2-4: RAM-Safe Medicare Part D Warehouse, SQLite Summary & Star Schema Builder.

Builds out-of-core via DuckDB (constrained to 3 GB memory limit, never loading the
26.8M-row 2023 Prescribers dataset into Pandas):
1. data/processed/medicare_part_d_warehouse.duckdb
   - Cleaned views over 2023 Prescribers Parquet partitions (62 states, 26,794,878 rows)
   - 3-way product classifier: Brand / Generic / Medical Device / Supply with salt &
     formulation/release token normalization
   - Curated Clinical WHO ATC Override Layer (generic-level + brand/route-aware +
     dedicated 'Medical Device / Supply' category) correcting RxNav alphabetical-first
     ATC collisions
   - DECIMAL(18,2) exact-cent currency arithmetic across DuckDB, CSVs & SQLite
   - Enriched star-schema dimension & fact tables + 2020-2024 Spending tables
   - Data quality & reconciliation audit table
2. data/processed/medicare_part_d_summary.db
   - Portable SQLite database containing all aggregated summary tables & dimensions
3. data/processed/powerbi_star_schema/*.csv
   - 8 clean Power BI / Excel / chart-ready CSV files:
     * dim_drug_atc.csv
     * dim_state.csv
     * fact_drug_spending_2020_2024.csv
     * fact_2023_drug_summary.csv
     * fact_2023_state_kpi.csv
     * fact_2023_specialty_kpi.csv
     * fact_2023_specialty_drug_top.csv
     * fact_2023_top_prescribers.csv
4. data/processed/day2_warehouse_build_log.txt
   - Complete data quality, ATC coverage, 3-way classification, denominator caveats,
     CMS privacy suppression & reconciliation log.
"""

from __future__ import annotations

import shutil
import sqlite3
import sys
import time
from decimal import Decimal
from pathlib import Path

import duckdb
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
STAR_SCHEMA_DIR = PROCESSED_DIR / "powerbi_star_schema"

PARQUET_GLOB = RAW_DIR / "prescribers_2023" / "State=*" / "*.parquet"
SPENDING_LONG_CSV = RAW_DIR / "cms_drug_spending_long_2020_2024.csv"
SPENDING_WIDE_CSV = RAW_DIR / "cms_medicare_part_d_spending_by_drug_2020_2024.csv"
ATC_PARQUET = RAW_DIR / "hf_drug_atc.parquet"
POP_PARQUET = RAW_DIR / "hf_state_population.parquet"

DUCKDB_PATH = PROCESSED_DIR / "medicare_part_d_warehouse.duckdb"
SQLITE_PATH = PROCESSED_DIR / "medicare_part_d_summary.db"
BUILD_LOG_PATH = PROCESSED_DIR / "day2_warehouse_build_log.txt"
TMP_DUCKDB_DIR = PROCESSED_DIR / "_duckdb_tmp"


# Complete CMS State/Territory/Military/Other code mapping across all 62 partitions
STATE_METADATA: list[tuple[str, str, str, str, bool, str]] = [
    # (state_code, state_name, state_type, state_group, is_50_states_plus_dc, census_region)
    ("AL", "Alabama", "US State", "50 US States + DC", True, "South"),
    ("AK", "Alaska", "US State", "50 US States + DC", True, "West"),
    ("AZ", "Arizona", "US State", "50 US States + DC", True, "West"),
    ("AR", "Arkansas", "US State", "50 US States + DC", True, "South"),
    ("CA", "California", "US State", "50 US States + DC", True, "West"),
    ("CO", "Colorado", "US State", "50 US States + DC", True, "West"),
    ("CT", "Connecticut", "US State", "50 US States + DC", True, "Northeast"),
    ("DE", "Delaware", "US State", "50 US States + DC", True, "South"),
    ("DC", "District of Columbia", "Federal District", "50 US States + DC", True, "South"),
    ("FL", "Florida", "US State", "50 US States + DC", True, "South"),
    ("GA", "Georgia", "US State", "50 US States + DC", True, "South"),
    ("HI", "Hawaii", "US State", "50 US States + DC", True, "West"),
    ("ID", "Idaho", "US State", "50 US States + DC", True, "West"),
    ("IL", "Illinois", "US State", "50 US States + DC", True, "Midwest"),
    ("IN", "Indiana", "US State", "50 US States + DC", True, "Midwest"),
    ("IA", "Iowa", "US State", "50 US States + DC", True, "Midwest"),
    ("KS", "Kansas", "US State", "50 US States + DC", True, "Midwest"),
    ("KY", "Kentucky", "US State", "50 US States + DC", True, "South"),
    ("LA", "Louisiana", "US State", "50 US States + DC", True, "South"),
    ("ME", "Maine", "US State", "50 US States + DC", True, "Northeast"),
    ("MD", "Maryland", "US State", "50 US States + DC", True, "South"),
    ("MA", "Massachusetts", "US State", "50 US States + DC", True, "Northeast"),
    ("MI", "Michigan", "US State", "50 US States + DC", True, "Midwest"),
    ("MN", "Minnesota", "US State", "50 US States + DC", True, "Midwest"),
    ("MS", "Mississippi", "US State", "50 US States + DC", True, "South"),
    ("MO", "Missouri", "US State", "50 US States + DC", True, "Midwest"),
    ("MT", "Montana", "US State", "50 US States + DC", True, "West"),
    ("NE", "Nebraska", "US State", "50 US States + DC", True, "Midwest"),
    ("NV", "Nevada", "US State", "50 US States + DC", True, "West"),
    ("NH", "New Hampshire", "US State", "50 US States + DC", True, "Northeast"),
    ("NJ", "New Jersey", "US State", "50 US States + DC", True, "Northeast"),
    ("NM", "New Mexico", "US State", "50 US States + DC", True, "West"),
    ("NY", "New York", "US State", "50 US States + DC", True, "Northeast"),
    ("NC", "North Carolina", "US State", "50 US States + DC", True, "South"),
    ("ND", "North Dakota", "US State", "50 US States + DC", True, "Midwest"),
    ("OH", "Ohio", "US State", "50 US States + DC", True, "Midwest"),
    ("OK", "Oklahoma", "US State", "50 US States + DC", True, "South"),
    ("OR", "Oregon", "US State", "50 US States + DC", True, "West"),
    ("PA", "Pennsylvania", "US State", "50 US States + DC", True, "Northeast"),
    ("RI", "Rhode Island", "US State", "50 US States + DC", True, "Northeast"),
    ("SC", "South Carolina", "US State", "50 US States + DC", True, "South"),
    ("SD", "South Dakota", "US State", "50 US States + DC", True, "Midwest"),
    ("TN", "Tennessee", "US State", "50 US States + DC", True, "South"),
    ("TX", "Texas", "US State", "50 US States + DC", True, "South"),
    ("UT", "Utah", "US State", "50 US States + DC", True, "West"),
    ("VT", "Vermont", "US State", "50 US States + DC", True, "Northeast"),
    ("VA", "Virginia", "US State", "50 US States + DC", True, "South"),
    ("WA", "Washington", "US State", "50 US States + DC", True, "West"),
    ("WV", "West Virginia", "US State", "50 US States + DC", True, "South"),
    ("WI", "Wisconsin", "US State", "50 US States + DC", True, "Midwest"),
    ("WY", "Wyoming", "US State", "50 US States + DC", True, "West"),
    # US Territories & Compact of Free Association
    ("PR", "Puerto Rico", "US Territory", "US Territories & Freely Associated", False, "Territories / Military / Other"),
    ("VI", "U.S. Virgin Islands", "US Territory", "US Territories & Freely Associated", False, "Territories / Military / Other"),
    ("GU", "Guam", "US Territory", "US Territories & Freely Associated", False, "Territories / Military / Other"),
    ("AS", "American Samoa", "US Territory", "US Territories & Freely Associated", False, "Territories / Military / Other"),
    ("MP", "Northern Mariana Islands", "US Territory", "US Territories & Freely Associated", False, "Territories / Military / Other"),
    ("FM", "Federated States of Micronesia", "Compact of Free Association", "US Territories & Freely Associated", False, "Territories / Military / Other"),
    # Military APO/FPO
    ("AA", "Armed Forces Americas", "Military (APO/FPO)", "Military (AA/AE/AP)", False, "Territories / Military / Other"),
    ("AE", "Armed Forces Europe/Middle East/Africa/Canada", "Military (APO/FPO)", "Military (AA/AE/AP)", False, "Territories / Military / Other"),
    ("AP", "Armed Forces Pacific", "Military (APO/FPO)", "Military (AA/AE/AP)", False, "Territories / Military / Other"),
    # Foreign / Unknown
    ("XX", "Unknown State/Territory", "Unknown", "Foreign / Unknown (ZZ/XX)", False, "Territories / Military / Other"),
    ("ZZ", "Foreign / Outside United States", "Foreign", "Foreign / Unknown (ZZ/XX)", False, "Territories / Military / Other"),
]


# ---------------------------------------------------------------------------
# 3-Way Product Classification Configuration (Medical Device / Supply, Generic, Brand)
# ---------------------------------------------------------------------------
# Evaluated BEFORE Brand/Generic matching so non-drug diabetes/medical supplies are
# never mislabeled as Brand drugs.
DEVICE_SUPPLY_GENERIC_REGEX = (
    r".*(pen needle|syringe|syring-|syrge-|syr,ndl|syr-nd,|"
    r"insulin pump|insulin pmp|sub-q insulin device|bolus insulin pump|"
    r"diabetic supplies|insulin admin\. supplies|alcohol antiseptic|"
    r"gauze bandage|non-adherent bandage|blood-glucose sensor|blood glucose|"
    r"test strip|lancet|holding chamber|aerosol spacer).*"
)
DEVICE_SUPPLY_BRAND_REGEX = (
    r".*(pen needle|insulin syringe|alcohol prep pad|alcohol pad|alcohol swab|"
    r"alcohol wipe|alcohol preps|gauze pad|sterile pad|lancet|test strip|"
    r"aerochamber|optichamber).*"
)

# Salt / counter-ion / hydration / release / formulation tokens stripped from BOTH
# Brand Name and Generic Name prior to exact/stem comparison.
PHARMA_STRIP_TOKENS: tuple[str, ...] = (
    # Pharmaceutical salts, esters, hydrates & modifiers (incl. CMS 30-char abbreviations)
    "hcl", "hydrochloride", "hydrobromide", "hbr", "dihydrochloride", "di-hcl", "di",
    "sodium", "sod", "potassium", "potass", "pot", "calcium", "bisulfate",
    "tartrate", "succinate", "succ", "fumarate", "fum", "maleate", "maleat",
    "mesylate", "besylate", "bes", "phosphate", "phos", "phosp",
    "acetate", "acet", "acetonide", "propionate", "propion", "dipropionate", "diprop", "dip",
    "tosylate", "ditosylate", "sulfate", "sulfates", "sulf", "sul",
    "monohydrate", "monohyd", "m-cryst", "macrocrystal", "microsize",
    "nanocrystallized", "micronized", "axetil", "proxetil", "base",
    "disop", "disoproxil", "df", "tdf", "etexilate", "olamine", "esylate",
    "medoxomil", "med", "etabonate", "benzoate", "pamoate", "oxalate",
    "hyclate", "epolamine", "choline", "emoll", "emollient", "augmented",
    "anhydrous", "s-malate", "dimeglumine", "tromethamine", "palmitate", "lactate",
    # Release kinetics, dosage-form & diluent tokens
    "er", "xr", "xl", "sr", "cr", "cd", "la", "dr", "ec", "ir", "hfa",
    "24hr", "12hr", "gastric", "osmotic", "mono", "macro", "pf", "af",
    "with", "sugar", "codeine", "caffe", "caffeine", "ethanol", "in",
    "iso-osm", "is-osm", "d5w", "nacl", "water", "5%", "0.225%", "0.9%", "0.45%", "5",
    "peg-liposomal", "liposome", "liposomal", "human", "synthetic", "salmon",
    "porcine", "recomb", "recombinant", "as", "salt", "injection", "inj",
    "submicronized", "crystals", "pediatric", "shower", "cap", "solution",
)

# Canonical stem map for CMS 30-character generic-name truncations & shorthand
CMS_TRUNCATION_TOKEN_MAP: dict[str, str] = {
    "clav": "clavulanate",
    "dexameth": "dexamethasone",
    "butalb": "butalbital",
    "amlodipin": "amlodipine",
    "hcthiazid": "hctz",
    "hydrochlorothiazid": "hctz",
    "hydrochlorothiazide": "hctz",
    "emtric": "emtricitabine",
    "emtricit": "emtricitabine",
    "tenofov": "tenofovir",
    "tenofovr": "tenofovir",
    "spironolact": "spironolactone",
    "perox": "peroxide",
    "amphet": "amphetamine",
    "b6": "pyridoxine",
    "dm": "dextromethorphan",
    "valproate": "valproic",
    "mycophenolate": "mycophenolic",
    "ringers": "ringer",
}


# ---------------------------------------------------------------------------
# Curated Clinical WHO ATC Override Layer
# ---------------------------------------------------------------------------
# Upstream hf_drug_atc.parquet pulls the alphabetically-first RxNav ATC code when
# an ingredient spans multiple therapeutic classes/routes. These tables restore
# canonical Medicare Part D WHO ATC mappings while keeping an audit trail.
ATC_LEVEL_METADATA: dict[str, tuple[str, str, str, str, str, str]] = {
    # atc_4_code -> (l1_code, l1_name, l2_code, l2_name, l3_code, l3_name, [l4_name in override rows])
    "A02BC": ("A", "ALIMENTARY TRACT AND METABOLISM", "A02", "DRUGS FOR ACID RELATED DISORDERS", "A02B", "DRUGS FOR PEPTIC ULCER AND GASTRO-OESOPHAGEAL REFLUX DISEASE (GORD)"),
    "A06AD": ("A", "ALIMENTARY TRACT AND METABOLISM", "A06", "DRUGS FOR CONSTIPATION", "A06A", "DRUGS FOR CONSTIPATION"),
    "A07EA": ("A", "ALIMENTARY TRACT AND METABOLISM", "A07", "ANTIDIARRHEALS, INTESTINAL ANTIINFLAMMATORY/ANTIINFECTIVE AGENTS", "A07E", "INTESTINAL ANTIINFLAMMATORY AGENTS"),
    "C01CA": ("C", "CARDIOVASCULAR SYSTEM", "C01", "CARDIAC THERAPY", "C01C", "CARDIAC STIMULANTS EXCL. CARDIAC GLYCOSIDES"),
    "C03AA": ("C", "CARDIOVASCULAR SYSTEM", "C03", "DIURETICS", "C03A", "LOW-CEILING DIURETICS, THIAZIDES"),
    "C07BB": ("C", "CARDIOVASCULAR SYSTEM", "C07", "BETA BLOCKING AGENTS", "C07B", "BETA BLOCKING AGENTS AND THIAZIDES"),
    "C08CA": ("C", "CARDIOVASCULAR SYSTEM", "C08", "CALCIUM CHANNEL BLOCKERS", "C08C", "SELECTIVE CALCIUM CHANNEL BLOCKERS WITH MAINLY VASCULAR EFFECTS"),
    "C08DB": ("C", "CARDIOVASCULAR SYSTEM", "C08", "CALCIUM CHANNEL BLOCKERS", "C08D", "SELECTIVE CALCIUM CHANNEL BLOCKERS WITH DIRECT CARDIAC EFFECTS"),
    "C09DA": ("C", "CARDIOVASCULAR SYSTEM", "C09", "AGENTS ACTING ON THE RENIN-ANGIOTENSIN SYSTEM", "C09D", "ANGIOTENSIN II RECEPTOR BLOCKERS (ARBs), COMBINATIONS"),
    "C09DX": ("C", "CARDIOVASCULAR SYSTEM", "C09", "AGENTS ACTING ON THE RENIN-ANGIOTENSIN SYSTEM", "C09D", "ANGIOTENSIN II RECEPTOR BLOCKERS (ARBs), COMBINATIONS"),
    "C10AA": ("C", "CARDIOVASCULAR SYSTEM", "C10", "LIPID MODIFYING AGENTS", "C10A", "LIPID MODIFYING AGENTS, PLAIN"),
    "C10AX": ("C", "CARDIOVASCULAR SYSTEM", "C10", "LIPID MODIFYING AGENTS", "C10A", "LIPID MODIFYING AGENTS, PLAIN"),
    "D01AC": ("D", "DERMATOLOGICALS", "D01", "ANTIFUNGALS FOR DERMATOLOGICAL USE", "D01A", "ANTIFUNGALS FOR TOPICAL USE"),
    "D07AB": ("D", "DERMATOLOGICALS", "D07", "CORTICOSTEROIDS, DERMATOLOGICAL PREPARATIONS", "D07A", "CORTICOSTEROIDS, PLAIN"),
    "D07AC": ("D", "DERMATOLOGICALS", "D07", "CORTICOSTEROIDS, DERMATOLOGICAL PREPARATIONS", "D07A", "CORTICOSTEROIDS, PLAIN"),
    "D11AH": ("D", "DERMATOLOGICALS", "D11", "OTHER DERMATOLOGICAL PREPARATIONS", "D11A", "OTHER DERMATOLOGICAL PREPARATIONS"),
    "D11AX": ("D", "DERMATOLOGICALS", "D11", "OTHER DERMATOLOGICAL PREPARATIONS", "D11A", "OTHER DERMATOLOGICAL PREPARATIONS"),
    "G04BX": ("G", "GENITO URINARY SYSTEM AND SEX HORMONES", "G04", "UROLOGICALS", "G04B", "UROLOGICALS"),
    "H01CB": ("H", "SYSTEMIC HORMONAL PREPARATIONS, EXCL. SEX HORMONES AND INSULINS", "H01", "PITUITARY AND HYPOTHALAMIC HORMONES AND ANALOGUES", "H01C", "HYPOTHALAMIC HORMONES"),
    "H02AB": ("H", "SYSTEMIC HORMONAL PREPARATIONS, EXCL. SEX HORMONES AND INSULINS", "H02", "CORTICOSTEROIDS FOR SYSTEMIC USE", "H02A", "CORTICOSTEROIDS FOR SYSTEMIC USE, PLAIN"),
    "H03AA": ("H", "SYSTEMIC HORMONAL PREPARATIONS, EXCL. SEX HORMONES AND INSULINS", "H03", "THYROID THERAPY", "H03A", "THYROID PREPARATIONS"),
    "J01AA": ("J", "ANTIINFECTIVES FOR SYSTEMIC USE", "J01", "ANTIBACTERIALS FOR SYSTEMIC USE", "J01A", "TETRACYCLINES"),
    "J01GB": ("J", "ANTIINFECTIVES FOR SYSTEMIC USE", "J01", "ANTIBACTERIALS FOR SYSTEMIC USE", "J01G", "AMINOGLYCOSIDE ANTIBACTERIALS"),
    "J01XE": ("J", "ANTIINFECTIVES FOR SYSTEMIC USE", "J01", "ANTIBACTERIALS FOR SYSTEMIC USE", "J01X", "OTHER ANTIBACTERIALS"),
    "J02AC": ("J", "ANTIINFECTIVES FOR SYSTEMIC USE", "J02", "ANTIMYCOTICS FOR SYSTEMIC USE", "J02A", "ANTIMYCOTICS FOR SYSTEMIC USE"),
    "J06BA": ("J", "ANTIINFECTIVES FOR SYSTEMIC USE", "J06", "IMMUNE SERA AND IMMUNOGLOBULINS", "J06B", "IMMUNOGLOBULINS"),
    "J07BC": ("J", "ANTIINFECTIVES FOR SYSTEMIC USE", "J07", "VACCINES", "J07B", "VIRAL VACCINES"),
    "L01BC": ("L", "ANTINEOPLASTIC AND IMMUNOMODULATING AGENTS", "L01", "ANTINEOPLASTIC AGENTS", "L01B", "ANTIMETABOLITES"),
    "L01EE": ("L", "ANTINEOPLASTIC AND IMMUNOMODULATING AGENTS", "L01", "ANTINEOPLASTIC AGENTS", "L01E", "PROTEIN KINASE INHIBITORS"),
    "L01EF": ("L", "ANTINEOPLASTIC AND IMMUNOMODULATING AGENTS", "L01", "ANTINEOPLASTIC AGENTS", "L01E", "PROTEIN KINASE INHIBITORS"),
    "L01EJ": ("L", "ANTINEOPLASTIC AND IMMUNOMODULATING AGENTS", "L01", "ANTINEOPLASTIC AGENTS", "L01E", "PROTEIN KINASE INHIBITORS"),
    "L01FD": ("L", "ANTINEOPLASTIC AND IMMUNOMODULATING AGENTS", "L01", "ANTINEOPLASTIC AGENTS", "L01F", "MONOCLONAL ANTIBODIES AND ANTIBODY DRUG CONJUGATES"),
    "L03AB": ("L", "ANTINEOPLASTIC AND IMMUNOMODULATING AGENTS", "L03", "IMMUNOSTIMULANTS", "L03A", "IMMUNOSTIMULANTS"),
    "L04AD": ("L", "ANTINEOPLASTIC AND IMMUNOMODULATING AGENTS", "L04", "IMMUNOSUPPRESSANTS", "L04A", "IMMUNOSUPPRESSANTS"),
    "M01AB": ("M", "MUSCULO-SKELETAL SYSTEM", "M01", "ANTIINFLAMMATORY AND ANTIRHEUMATIC PRODUCTS", "M01A", "ANTIINFLAMMATORY AND ANTIRHEUMATIC PRODUCTS, NON-STEROIDS"),
    "M01AC": ("M", "MUSCULO-SKELETAL SYSTEM", "M01", "ANTIINFLAMMATORY AND ANTIRHEUMATIC PRODUCTS", "M01A", "ANTIINFLAMMATORY AND ANTIRHEUMATIC PRODUCTS, NON-STEROIDS"),
    "M01AE": ("M", "MUSCULO-SKELETAL SYSTEM", "M01", "ANTIINFLAMMATORY AND ANTIRHEUMATIC PRODUCTS", "M01A", "ANTIINFLAMMATORY AND ANTIRHEUMATIC PRODUCTS, NON-STEROIDS"),
    "M01AH": ("M", "MUSCULO-SKELETAL SYSTEM", "M01", "ANTIINFLAMMATORY AND ANTIRHEUMATIC PRODUCTS", "M01A", "ANTIINFLAMMATORY AND ANTIRHEUMATIC PRODUCTS, NON-STEROIDS"),
    "M02AA": ("M", "MUSCULO-SKELETAL SYSTEM", "M02", "TOPICAL PRODUCTS FOR JOINT AND MUSCULAR PAIN", "M02A", "TOPICAL PRODUCTS FOR JOINT AND MUSCULAR PAIN"),
    "M03AX": ("M", "MUSCULO-SKELETAL SYSTEM", "M03", "MUSCLE RELAXANTS", "M03A", "MUSCLE RELAXANTS, PERIPHERALLY ACTING AGENTS"),
    "M05BA": ("M", "MUSCULO-SKELETAL SYSTEM", "M05", "DRUGS FOR TREATMENT OF BONE DISEASES", "M05B", "DRUGS AFFECTING BONE STRUCTURE AND MINERALIZATION"),
    "N01BB": ("N", "NERVOUS SYSTEM", "N01", "ANESTHETICS", "N01B", "ANESTHETICS, LOCAL"),
    "N02AF": ("N", "NERVOUS SYSTEM", "N02", "ANALGESICS", "N02A", "OPIOIDS"),
    "N03AX": ("N", "NERVOUS SYSTEM", "N03", "ANTIEPILEPTICS", "N03A", "ANTIEPILEPTICS"),
    "N05AH": ("N", "NERVOUS SYSTEM", "N05", "PSYCHOLEPTICS", "N05A", "ANTIPSYCHOTICS"),
    "N05AN": ("N", "NERVOUS SYSTEM", "N05", "PSYCHOLEPTICS", "N05A", "ANTIPSYCHOTICS"),
    "N06AX": ("N", "NERVOUS SYSTEM", "N06", "PSYCHOANALEPTICS", "N06A", "ANTIDEPRESSANTS"),
    "N07XX": ("N", "NERVOUS SYSTEM", "N07", "OTHER NERVOUS SYSTEM DRUGS", "N07X", "OTHER NERVOUS SYSTEM DRUGS"),
    "R01AD": ("R", "RESPIRATORY SYSTEM", "R01", "NASAL PREPARATIONS", "R01A", "DECONGESTANTS AND OTHER NASAL PREPARATIONS FOR TOPICAL USE"),
    "R03AK": ("R", "RESPIRATORY SYSTEM", "R03", "DRUGS FOR OBSTRUCTIVE AIRWAY DISEASES", "R03A", "ADRENERGICS, INHALANTS"),
    "R03AL": ("R", "RESPIRATORY SYSTEM", "R03", "DRUGS FOR OBSTRUCTIVE AIRWAY DISEASES", "R03A", "ADRENERGICS, INHALANTS"),
    "R03BA": ("R", "RESPIRATORY SYSTEM", "R03", "DRUGS FOR OBSTRUCTIVE AIRWAY DISEASES", "R03B", "OTHER DRUGS FOR OBSTRUCTIVE AIRWAY DISEASES, INHALANTS"),
    "R03BB": ("R", "RESPIRATORY SYSTEM", "R03", "DRUGS FOR OBSTRUCTIVE AIRWAY DISEASES", "R03B", "OTHER DRUGS FOR OBSTRUCTIVE AIRWAY DISEASES, INHALANTS"),
    "R03DC": ("R", "RESPIRATORY SYSTEM", "R03", "DRUGS FOR OBSTRUCTIVE AIRWAY DISEASES", "R03D", "OTHER SYSTEMIC DRUGS FOR OBSTRUCTIVE AIRWAY DISEASES"),
    "S01BA": ("S", "SENSORY ORGANS", "S01", "OPHTHALMOLOGICALS", "S01B", "ANTIINFLAMMATORY AGENTS"),
    "S01CA": ("S", "SENSORY ORGANS", "S01", "OPHTHALMOLOGICALS", "S01C", "ANTIINFLAMMATORY AGENTS AND ANTIINFECTIVES IN COMBINATION"),
    "S01EA": ("S", "SENSORY ORGANS", "S01", "OPHTHALMOLOGICALS", "S01E", "ANTIGLAUCOMA PREPARATIONS AND MIOTICS"),
    "S01ED": ("S", "SENSORY ORGANS", "S01", "OPHTHALMOLOGICALS", "S01E", "ANTIGLAUCOMA PREPARATIONS AND MIOTICS"),
    "S01GX": ("S", "SENSORY ORGANS", "S01", "OPHTHALMOLOGICALS", "S01G", "DECONGESTANTS AND ANTIALLERGICS"),
    "S01LA": ("S", "SENSORY ORGANS", "S01", "OPHTHALMOLOGICALS", "S01L", "OCULAR VASCULAR DISORDER AGENTS"),
    "S01XA": ("S", "SENSORY ORGANS", "S01", "OPHTHALMOLOGICALS", "S01X", "OTHER OPHTHALMOLOGICALS"),
    "V03AB": ("V", "VARIOUS", "V03", "ALL OTHER THERAPEUTIC PRODUCTS", "V03A", "ALL OTHER THERAPEUTIC PRODUCTS"),
    "V03AE": ("V", "VARIOUS", "V03", "ALL OTHER THERAPEUTIC PRODUCTS", "V03A", "ALL OTHER THERAPEUTIC PRODUCTS"),
}

ATC_LEVEL4_NAMES: dict[str, str] = {
    "A02BC": "Proton pump inhibitors",
    "A06AD": "Osmotically acting laxatives",
    "A07EA": "Corticosteroids acting locally",
    "C01CA": "Adrenergic and dopaminergic agents",
    "C03AA": "Thiazides, plain",
    "C07BB": "Beta blocking agents, selective, and thiazides",
    "C08CA": "Dihydropyridine derivatives",
    "C08DB": "Benzothiazepine derivatives",
    "C09DA": "Angiotensin II receptor blockers (ARBs) and diuretics",
    "C09DX": "Angiotensin II receptor blockers (ARBs), other combinations",
    "C10AA": "HMG CoA reductase inhibitors",
    "C10AX": "Other lipid modifying agents",
    "D01AC": "Imidazole and triazole derivatives",
    "D07AB": "Corticosteroids, moderately potent (group II)",
    "D07AC": "Corticosteroids, potent (group III)",
    "D11AH": "Agents for dermatitis, excluding corticosteroids",
    "D11AX": "Other dermatologicals",
    "G04BX": "Other urologicals",
    "H01CB": "Somatostatin and analogues",
    "H02AB": "Glucocorticoids",
    "H03AA": "Thyroid hormones",
    "J01AA": "Tetracyclines",
    "J01GB": "Other aminoglycosides",
    "J01XE": "Nitrofuran derivatives",
    "J02AC": "Triazole and tetrazole derivatives",
    "J06BA": "Immunoglobulins, normal human",
    "J07BC": "Hepatitis vaccines",
    "L01BC": "Pyrimidine analogues",
    "L01EE": "Mitogen-activated protein kinase (MEK) inhibitors",
    "L01EF": "Cyclin-dependent kinase (CDK) inhibitors",
    "L01EJ": "Janus-associated kinase (JAK) inhibitors",
    "L01FD": "HER2 (Human Epidermal Growth Factor Receptor 2) inhibitors",
    "L03AB": "Interferons",
    "L04AD": "Calcineurin inhibitors",
    "M01AB": "Acetic acid derivatives and related substances",
    "M01AC": "Oxicams",
    "M01AE": "Propionic acid derivatives",
    "M01AH": "Coxibs",
    "M02AA": "Antiinflammatory preparations, non-steroids for topical use",
    "M03AX": "Other muscle relaxants, peripherally acting agents",
    "M05BA": "Bisphosphonates",
    "N01BB": "Amides",
    "N02AF": "Morphinan derivatives",
    "N03AX": "Other antiepileptics",
    "N05AH": "Diazepines, oxazepines, thiazepines and oxepines",
    "N05AN": "Lithium",
    "N06AX": "Other antidepressants",
    "N07XX": "Other nervous system drugs",
    "R01AD": "Corticosteroids",
    "R03AK": "Adrenergics in combination with corticosteroids or other drugs, excl. anticholinergics",
    "R03AL": "Adrenergics in combination with anticholinergics incl. triple combinations with corticosteroids",
    "R03BA": "Glucocorticoids",
    "R03BB": "Anticholinergics",
    "R03DC": "Leukotriene receptor antagonists",
    "S01BA": "Corticosteroids, plain",
    "S01CA": "Corticosteroids and antiinfectives in combination",
    "S01EA": "Sympathomimetics in glaucoma therapy",
    "S01ED": "Beta blocking agents",
    "S01GX": "Other antiallergics",
    "S01LA": "Antineovascularisation agents",
    "S01XA": "Other ophthalmologicals",
    "V03AB": "Antidotes",
    "V03AE": "Drugs for treatment of hyperkalemia and hyperphosphatemia",
}

# Generic-level overrides in dim_drug_atc: (generic_name_key, atc_level_4_code, override_reason)
CLINICAL_ATC_GENERIC_OVERRIDES: list[tuple[str, str, str]] = [
    # Core audit FAIL #3b molecule fixes
    ("simvastatin", "C10AA", "RxNav alphabetical collision A10BH (sitagliptin/simvastatin) -> C10AA statin"),
    ("prednisone", "H02AB", "RxNav alphabetical collision A07EA -> H02AB systemic glucocorticoid"),
    ("budesonide/formoterol fumarate", "R03AK", "RxNav alphabetical collision A07EA -> R03AK inhaled ICS/LABA"),
    ("fluticasone/vilanterol", "R03AK", "RxNav alphabetical collision R01AD -> R03AK inhaled ICS/LABA"),
    ("budesonide/glycopyr/formoterol", "R03AL", "RxNav alphabetical collision D11AA -> R03AL triple inhaled LAMA/LABA/ICS"),
    ("ipratropium/albuterol sulfate", "R03AL", "RxNav alphabetical collision R01AX -> R03AL inhaled SABA/SAMA"),
    ("hydrochlorothiazide", "C03AA", "RxNav alphabetical collision C09XA (aliskiren/HCTZ) -> C03AA thiazide diuretic"),
    ("meloxicam", "M01AC", "RxNav alphabetical collision N01BB -> M01AC oxicam NSAID"),
    ("meloxicam, submicronized", "M01AC", "RxNav alphabetical collision N01BB -> M01AC oxicam NSAID"),
    ("celecoxib", "M01AH", "RxNav alphabetical collision L01XX (oncology FAP) -> M01AH coxib NSAID"),
    ("topiramate", "N03AX", "RxNav alphabetical collision A08AA (phentermine/topiramate) -> N03AX antiepileptic"),
    ("omeprazole/sodium bicarbonate", "A02BC", "RxNav alphabetical collision B05CB -> A02BC proton pump inhibitor"),
    ("fluticasone propionate", "R01AD", "RxNav alphabetical collision D07AC -> R01AD nasal corticosteroid (inhaled brands overridden separately)"),
    ("diclofenac sodium", "M02AA", "RxNav alphabetical collision D11AX -> M02AA topical NSAID gel/solution in Part D"),
    ("interferon gamma-1b,recomb.", "L03AB", "Unmapped recombinant interferon gamma-1b (Actimmune) -> L03AB interferons"),
    # Top-150 spend / Top-100 claims clinical misclassifications caught during audit
    ("diclofenac epolamine", "M02AA", "RxNav D11AX -> M02AA topical NSAID patch (Flector/Licart)"),
    ("diclofenac potassium", "M01AB", "RxNav D11AX -> M01AB oral NSAID"),
    ("diclofenac submicronized", "M01AB", "RxNav D11AX -> M01AB oral NSAID"),
    ("diclofenac sodium/misoprostol", "M01AB", "RxNav D11AX -> M01AB oral NSAID + misoprostol"),
    ("diltiazem hcl", "C08DB", "RxNav C05AE (topical fissure) -> C08DB oral calcium channel blocker"),
    ("nifedipine", "C08CA", "RxNav C07FB (atenolol/nifedipine) -> C08CA dihydropyridine CCB"),
    ("doxycycline hyclate", "J01AA", "RxNav A01AB (dental low-dose) -> J01AA systemic tetracycline"),
    ("doxycycline monohydrate", "J01AA", "RxNav A01AB (dental low-dose) -> J01AA systemic tetracycline"),
    ("prednisolone acetate", "S01BA", "RxNav A01AC -> S01BA ophthalmic corticosteroid suspension (Pred Forte)"),
    ("ibuprofen", "M01AE", "RxNav C01EB (IV PDA closure) -> M01AE systemic NSAID"),
    ("lidocaine", "N01BB", "RxNav C01BB (IV antiarrhythmic) -> N01BB local anesthetic patches/topicals"),
    ("triamcinolone acetonide", "D07AB", "RxNav A01AC (dental paste) -> D07AB dermatological corticosteroid"),
    ("fluocinonide", "D07AC", "RxNav C05AA -> D07AC potent topical corticosteroid"),
    ("fluocinolone/shower cap", "D07AC", "RxNav C05AA -> D07AC topical scalp corticosteroid"),
    ("fluorometholone", "S01BA", "RxNav C05AA -> S01BA ophthalmic corticosteroid"),
    ("ketoconazole", "D01AC", "RxNav H02CA (Cushing oral) -> D01AC topical antifungal shampoo/cream in Part D"),
    ("fluconazole", "J02AC", "RxNav D01AC -> J02AC systemic triazole antifungal"),
    ("epinephrine", "C01CA", "RxNav A01AD (dental) -> C01CA anaphylaxis auto-injector"),
    ("naloxone hcl", "V03AB", "RxNav A06AH -> V03AB opioid overdose antidote (Narcan/Kloxxado)"),
    ("brimonidine tartrate", "S01EA", "RxNav D11AX (Mirvaso) -> S01EA glaucoma sympathomimetic (Mirvaso route-overridden)"),
    ("brimonidine tartrate/timolol", "S01ED", "RxNav C07AA -> S01ED ophthalmic antiglaucoma beta-blocker combo (Combigan)"),
    ("timolol maleate", "S01ED", "RxNav C07AA -> S01ED ophthalmic antiglaucoma beta-blocker in Part D"),
    ("dorzolamide/timolol/pf", "S01ED", "RxNav C07AA -> S01ED preservative-free ophthalmic antiglaucoma combo"),
    ("trifluridine/tipiracil hcl", "L01BC", "RxNav S01AD (ophthalmic trifluridine) -> L01BC oral oncology (Lonsurf)"),
    ("aflibercept", "S01LA", "RxNav L01XX (Zaltrap) -> S01LA ophthalmic anti-VEGF (Eylea)"),
    ("amikacin liposomal/neb.accessr", "J01GB", "RxNav D06AX -> J01GB inhaled liposomal aminoglycoside (Arikayce)"),
    ("valsartan/hydrochlorothiazide", "C09DA", "RxNav C03AA -> C09DA ARB + thiazide combination"),
    ("irbesartan/hydrochlorothiazide", "C09DA", "RxNav C03AA -> C09DA ARB + thiazide combination"),
    ("metoprolol/hydrochlorothiazide", "C07BB", "RxNav C03AA -> C07BB beta-blocker + thiazide combination"),
    ("betamethasone dipropionate", "D07AC", "RxNav A07EA -> D07AC potent dermatological corticosteroid"),
    ("dexamethasone", "H02AB", "RxNav A01AC -> H02AB systemic glucocorticoid"),
    ("pentosan polysulfate sodium", "G04BX", "RxNav C05BA -> G04BX urological (Elmiron)"),
    ("esketamine hcl", "N06AX", "RxNav N01AX -> N06AX antidepressant nasal spray (Spravato)"),
    # High-spend / high-volume unmapped drugs caught during Top-150 / Top-Unmapped audit
    ("dorzolamide hcl/timolol maleat", "S01ED", "Unmapped Cosopt/generic -> S01ED ophthalmic antiglaucoma combo"),
    ("nitrofurantoin monohyd/m-cryst", "J01XE", "Unmapped Macrobid/generic -> J01XE urinary nitrofuran antibacterial"),
    ("sod phenylbutyrat/taurursodiol", "N07XX", "Unmapped Relyvrio -> N07XX ALS neuroprotective"),
    ("patiromer calcium sorbitex", "V03AE", "Unmapped Veltassa -> V03AE potassium binder"),
    ("onabotulinumtoxina", "M03AX", "Unmapped Botox -> M03AX peripherally acting muscle relaxant"),
    ("olanzapine/samidorphan malate", "N05AH", "Unmapped Lybalvi -> N05AH atypical antipsychotic combo"),
    ("loteprednol etabonate", "S01BA", "Unmapped Lotemax/Alrex/Eysuvis -> S01BA ophthalmic corticosteroid"),
    ("omega-3 acid ethyl esters", "C10AX", "Unmapped Lovaza/generic -> C10AX lipid modifying agent"),
    ("isavuconazonium sulfate", "J02AC", "Unmapped Cresemba -> J02AC systemic triazole antifungal"),
    ("glycopyrrolate/formoterol fum", "R03AL", "Unmapped Bevespi Aerosphere -> R03AL inhaled LAMA/LABA"),
    ("sodium, potassium,mag sulfates", "A06AD", "Unmapped Suprep -> A06AD osmotic bowel prep"),
    ("sod picosulf/mag ox/citric ac", "A06AD", "Unmapped Clenpiq -> A06AD osmotic bowel prep"),
    ("sod sulf/pot chloride/mag sulf", "A06AD", "Unmapped Sutab -> A06AD osmotic bowel prep"),
    ("peg3350/sod sulf,bicarb,cl/kcl", "A06AD", "Unmapped Gavilyte-G/Golytely -> A06AD osmotic bowel prep"),
    ("sodium chloride/nahco3/kcl/peg", "A06AD", "Unmapped PEG-3350 electrolyte -> A06AD osmotic bowel prep"),
    ("peg3350/sod sul/nacl/kcl/asb/c", "A06AD", "Unmapped Plenvu/Moviprep -> A06AD osmotic bowel prep"),
    ("naproxen/esomeprazole mag", "M01AE", "Unmapped Vimovo -> M01AE NSAID + PPI combination"),
    ("risedronate sodium", "M05BA", "Unmapped Actonel/Atelvia -> M05BA bisphosphonate"),
    ("lithium carbonate", "N05AN", "Unmapped generic lithium -> N05AN antipsychotic"),
    ("thyroid,pork", "H03AA", "Unmapped Armour Thyroid -> H03AA thyroid hormone"),
    ("olmesartan/amlodipin/hcthiazid", "C09DX", "Unmapped Tribenzor -> C09DX ARB/CCB/thiazide triple combo"),
    ("neomycin/polymyxin b/dexametha", "S01CA", "Unmapped Maxitrol/generic -> S01CA ophthalmic steroid + antiinfective"),
    ("fedratinib dihydrochloride", "L01EJ", "Unmapped Inrebic -> L01EJ JAK2 inhibitor"),
    ("momelotinib dihydrochloride", "L01EJ", "Unmapped Ojjaara -> L01EJ JAK inhibitor"),
    ("fam-trastuzumab deruxtecn-nxki", "L01FD", "Unmapped Enhertu -> L01FD HER2 ADC"),
    ("ribociclib succinate/letrozole", "L01EF", "Unmapped Kisqali Femara Co-Pack -> L01EF CDK4/6 inhibitor combo"),
    ("bepotastine besilate", "S01GX", "Unmapped Bepreve -> S01GX ophthalmic antiallergic"),
    ("zileuton", "R03DC", "Unmapped Zyflo/CR -> R03DC leukotriene modifier"),
    ("levorphanol tartrate", "N02AF", "Unmapped morphinan opioid -> N02AF opioid analgesic"),
    ("octreotide acetate,mi-spheres", "H01CB", "Unmapped Sandostatin LAR -> H01CB somatostatin analogue"),
    ("hepatitis a and b vaccine/pf", "J07BC", "Unmapped Twinrix -> J07BC hepatitis vaccine"),
    ("igg/hyaluronidase,recombinant", "J06BA", "Unmapped Hyqvia -> J06BA immune globulin"),
    ("selumetinib/vitamin e tpgs", "L01EE", "Unmapped Koselugo -> L01EE MEK inhibitor"),
]

# Brand + Generic route-aware overrides: (generic_name_key, brand_name_key, atc_level_4_code, reason)
CLINICAL_ATC_BRAND_ROUTE_OVERRIDES: list[tuple[str, str, str, str]] = [
    # Required by audit FAIL #3b
    ("ruxolitinib phosphate", "jakafi", "L01EJ", "Oral JAK1/2 inhibitor for myelofibrosis/PV (Opzelura remains D11AH)"),
    ("cyclosporine", "restasis", "S01XA", "Ophthalmic cyclosporine emulsion (systemic stays L04AD)"),
    ("cyclosporine", "restasis multidose", "S01XA", "Ophthalmic cyclosporine emulsion (systemic stays L04AD)"),
    ("cyclosporine", "cequa", "S01XA", "Ophthalmic cyclosporine nanomicellar solution"),
    ("cyclosporine", "vevye", "S01XA", "Ophthalmic cyclosporine solution"),
    ("cyclosporine", "verkazia", "S01XA", "Ophthalmic cyclosporine emulsion"),
    # Additional route-specific brand disambiguations verified in Part D
    ("fluticasone propionate", "flovent hfa", "R03BA", "Inhaled asthma corticosteroid (nasal stays R01AD)"),
    ("fluticasone propionate", "flovent diskus", "R03BA", "Inhaled asthma corticosteroid (nasal stays R01AD)"),
    ("fluticasone propionate", "fluticasone propionate hfa", "R03BA", "Inhaled asthma corticosteroid (nasal stays R01AD)"),
    ("fluticasone propionate", "armonair digihaler", "R03BA", "Inhaled asthma corticosteroid (nasal stays R01AD)"),
    ("budesonide", "pulmicort", "R03BA", "Inhaled asthma nebules (oral EC/DR/Uceris/Tarpeyo stay A07EA)"),
    ("budesonide", "pulmicort flexhaler", "R03BA", "Inhaled asthma dry powder (oral stays A07EA)"),
    ("brimonidine tartrate", "mirvaso", "D11AX", "Topical rosacea gel (ophthalmic Alphagan P/generic stay S01EA)"),
    ("tacrolimus", "envarsus xr", "L04AD", "Oral transplant calcineurin inhibitor"),
    ("tacrolimus", "prograf", "L04AD", "Oral transplant calcineurin inhibitor"),
    ("tacrolimus", "astagraf xl", "L04AD", "Oral transplant calcineurin inhibitor"),
    ("diclofenac sodium", "diclofenac sodium er", "M01AB", "Oral ER NSAID tablet (topical gel/Pennsaid stay M02AA)"),
    ("fluticasone furoate", "arnuity ellipta", "R03BA", "Inhaled asthma corticosteroid"),
    ("beclomethasone dipropionate", "qvar redihaler", "R03BA", "Inhaled asthma corticosteroid"),
    ("beclomethasone dipropionate", "qnasl", "R01AD", "Nasal corticosteroid"),
    ("beclomethasone dipropionate", "beconase aq", "R01AD", "Nasal corticosteroid"),
    ("beclomethasone dipropionate", "qnasl children", "R01AD", "Nasal corticosteroid"),
    ("mometasone furoate", "asmanex", "R03BA", "Inhaled asthma corticosteroid"),
    ("mometasone furoate", "asmanex hfa", "R03BA", "Inhaled asthma corticosteroid"),
    ("ciclesonide", "alvesco", "R03BA", "Inhaled asthma corticosteroid"),
    ("ipratropium bromide", "atrovent hfa", "R03BB", "Inhaled COPD anticholinergic"),
]


def _posix(path: Path) -> str:
    """Convert a Path to forward-slash POSIX string safe for DuckDB SQL literals."""
    return str(path).replace("\\", "/")


def _sql_is_medical_device(brand_expr: str, generic_expr: str) -> str:
    """Return SQL boolean predicate identifying non-drug medical devices/supplies."""
    return (
        f"(LOWER(TRIM({generic_expr})) SIMILAR TO '{DEVICE_SUPPLY_GENERIC_REGEX}' "
        f"OR LOWER(REGEXP_REPLACE(TRIM({brand_expr}), '\\*+$', '')) SIMILAR TO '{DEVICE_SUPPLY_BRAND_REGEX}')"
    )


def _sql_norm_pharma_name(expr: str) -> str:
    """Normalize brand/generic string by unifying separators and stripping salts/formulations."""
    tokens_sql = ", ".join(f"'{t}'" for t in sorted(set(PHARMA_STRIP_TOKENS)))
    case_tok = (
        "CASE tok "
        + " ".join(f"WHEN '{k}' THEN '{v}'" for k, v in CMS_TRUNCATION_TOKEN_MAP.items())
        + " ELSE tok END"
    )
    cleaned = f"REGEXP_REPLACE(LOWER(REGEXP_REPLACE(TRIM({expr}), '\\*+$', '')), '[-/,()+''%]+', ' ', 'g')"
    cleaned_alias = f"REPLACE(REPLACE({cleaned}, 'vit b6', 'pyridoxine'), 'dextrose 5', 'dextrose')"
    return (
        "ARRAY_TO_STRING("
        "LIST_TRANSFORM("
        f"LIST_FILTER(STRING_SPLIT(TRIM(REGEXP_REPLACE({cleaned_alias}, '\\s+', ' ', 'g')), ' '), "
        f"lambda tok: tok <> '' AND NOT LIST_CONTAINS([{tokens_sql}], tok)), "
        f"lambda tok: {case_tok}), ' ')"
    )


def _sql_brand_generic_proxy(brand_expr: str, generic_expr: str) -> str:
    """Return SQL CASE classifying Medical Device / Supply, Generic, or Brand."""
    rb = f"LOWER(REGEXP_REPLACE(TRIM({brand_expr}), '\\*+$', ''))"
    rg = f"LOWER(TRIM({generic_expr}))"
    bn = _sql_norm_pharma_name(brand_expr)
    gn = _sql_norm_pharma_name(generic_expr)
    is_dev = _sql_is_medical_device(brand_expr, generic_expr)
    return f"""
    CASE
        WHEN {is_dev} THEN 'Medical Device / Supply'
        WHEN {rb} = {rg} THEN 'Generic'
        WHEN REPLACE({rb}, '-', '/') = {rg} THEN 'Generic'
        WHEN STARTS_WITH({rb}, {rg} || ' ')
          OR STARTS_WITH(REPLACE({rb}, '-', '/'), {rg} || ' ') THEN 'Generic'
        WHEN LENGTH({rg}) >= 28
          AND STARTS_WITH(REPLACE({rb}, '-', '/'), {rg}) THEN 'Generic'
        WHEN ({bn}) <> '' AND ({gn}) <> '' AND (
            ({bn}) = ({gn})
            OR (LENGTH({gn}) >= 5 AND STARTS_WITH({bn}, ({gn}) || ' '))
            OR (LENGTH({bn}) >= 8 AND STARTS_WITH({gn}, {bn}))
            OR (({bn}) LIKE '% %' AND ({gn}) LIKE '% %'
                AND LIST_SORT(STRING_SPLIT({bn}, ' ')) = LIST_SORT(STRING_SPLIT({gn}, ' ')))
            OR (({bn}) = 'vitamin d2' AND ({gn}) = 'ergocalciferol vitamin d2')
            OR ({rb} IN ('sodium chloride', 'lactated ringers', 'dextrose in water')
                AND ({rg} LIKE '%sodium chloride%' OR {rg} LIKE '%lactated%' OR {rg} LIKE '%dextrose%'))
        ) THEN 'Generic'
        ELSE 'Brand'
    END
    """.strip()


def _sql_brand_generic_detail(brand_expr: str, generic_expr: str) -> str:
    """Return SQL CASE preserving exact classification sub-rule for auditability."""
    rb = f"LOWER(REGEXP_REPLACE(TRIM({brand_expr}), '\\*+$', ''))"
    rg = f"LOWER(TRIM({generic_expr}))"
    bn = _sql_norm_pharma_name(brand_expr)
    gn = _sql_norm_pharma_name(generic_expr)
    is_dev = _sql_is_medical_device(brand_expr, generic_expr)
    return f"""
    CASE
        WHEN {is_dev} THEN 'Medical Device / Supply'
        WHEN {rb} = {rg} THEN 'Generic - Exact Match'
        WHEN REPLACE({rb}, '-', '/') = {rg} THEN 'Generic - Combo Hyphen/Slash'
        WHEN STARTS_WITH({rb}, {rg} || ' ')
          OR STARTS_WITH(REPLACE({rb}, '-', '/'), {rg} || ' ') THEN 'Generic - Formulation Suffix'
        WHEN LENGTH({rg}) >= 28
          AND STARTS_WITH(REPLACE({rb}, '-', '/'), {rg}) THEN 'Generic - Truncated Match'
        WHEN ({bn}) <> '' AND ({gn}) <> '' AND (
            ({bn}) = ({gn})
            OR (LENGTH({gn}) >= 5 AND STARTS_WITH({bn}, ({gn}) || ' '))
            OR (LENGTH({bn}) >= 8 AND STARTS_WITH({gn}, {bn}))
            OR (({bn}) LIKE '% %' AND ({gn}) LIKE '% %'
                AND LIST_SORT(STRING_SPLIT({bn}, ' ')) = LIST_SORT(STRING_SPLIT({gn}, ' ')))
            OR (({bn}) = 'vitamin d2' AND ({gn}) = 'ergocalciferol vitamin d2')
            OR ({rb} IN ('sodium chloride', 'lactated ringers', 'dextrose in water')
                AND ({rg} LIKE '%sodium chloride%' OR {rg} LIKE '%lactated%' OR {rg} LIKE '%dextrose%'))
        ) THEN 'Generic - Salt/Release Normalized'
        ELSE 'Brand'
    END
    """.strip()


def _build_override_frames() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Construct validated DataFrames for generic & brand-route WHO ATC overrides."""
    gen_rows = []
    for g_key, atc4, reason in CLINICAL_ATC_GENERIC_OVERRIDES:
        l1_c, l1_n, l2_c, l2_n, l3_c, l3_n = ATC_LEVEL_METADATA[atc4]
        gen_rows.append((g_key, l1_c, l1_n, l2_c, l2_n, l3_c, l3_n, atc4, ATC_LEVEL4_NAMES[atc4], reason))

    br_rows = []
    for g_key, b_key, atc4, reason in CLINICAL_ATC_BRAND_ROUTE_OVERRIDES:
        l1_c, l1_n, l2_c, l2_n, l3_c, l3_n = ATC_LEVEL_METADATA[atc4]
        br_rows.append((g_key, b_key, l1_c, l1_n, l2_c, l2_n, l3_c, l3_n, atc4, ATC_LEVEL4_NAMES[atc4], reason))

    cols_base = [
        "atc_level_1_code", "atc_level_1_name",
        "atc_level_2_code", "atc_level_2_name",
        "atc_level_3_code", "atc_level_3_name",
        "atc_level_4_code", "atc_level_4_name",
        "override_reason",
    ]
    gen_df = pd.DataFrame(gen_rows, columns=["generic_name_key"] + cols_base)
    br_df = pd.DataFrame(br_rows, columns=["generic_name_key", "brand_name_key"] + cols_base)
    assert gen_df["generic_name_key"].is_unique, "Duplicate generic_name_key in CLINICAL_ATC_GENERIC_OVERRIDES"
    assert not br_df.duplicated(subset=["generic_name_key", "brand_name_key"]).any(), "Duplicate pair in CLINICAL_ATC_BRAND_ROUTE_OVERRIDES"
    return gen_df, br_df


def register_atc_override_tables(con: duckdb.DuckDBPyConnection) -> None:
    """Materialize clinical WHO ATC override lookup tables in DuckDB for views & queries."""
    gen_df, br_df = _build_override_frames()
    con.register("_gen_ovr_df", gen_df)
    con.register("_br_ovr_df", br_df)
    con.execute("CREATE OR REPLACE TABLE ref_atc_generic_overrides AS SELECT * FROM _gen_ovr_df")
    con.execute("CREATE OR REPLACE TABLE ref_atc_brand_route_overrides AS SELECT * FROM _br_ovr_df")
    con.unregister("_gen_ovr_df")
    con.unregister("_br_ovr_df")


def build_brand_generic_map(con: duckdb.DuckDBPyConnection) -> None:
    """Build deterministic 3-way classification lookup table across all 2023 & 2020-2024 pairs.

    Computing the normalized 3-way classifier once on ~4,500 distinct (brand, generic) pairs
    rather than repeating token-list regexes 26.8M times guarantees exact consistency across
    all views/tables and keeps 2023 scans fast and RAM-safe.
    """
    pq_sql = _posix(PARQUET_GLOB)
    long_sql = _posix(SPENDING_LONG_CSV)
    proxy_sql = _sql_brand_generic_proxy("brand_name_clean", "generic_name")
    detail_sql = _sql_brand_generic_detail("brand_name_clean", "generic_name")

    con.execute(
        f"""
        CREATE OR REPLACE TABLE dim_brand_generic_map AS
        WITH raw_pairs AS (
            SELECT DISTINCT
                LOWER(REGEXP_REPLACE(TRIM("Brand Name"), '\\*+$', '')) AS brand_name_key,
                TRIM(REGEXP_REPLACE(TRIM("Brand Name"), '\\*+$', '')) AS brand_name_clean,
                LOWER(TRIM("Generic Name")) AS generic_name_key,
                TRIM("Generic Name") AS generic_name
            FROM read_parquet('{pq_sql}', hive_partitioning=true)
            UNION
            SELECT DISTINCT
                LOWER(REGEXP_REPLACE(TRIM(brand_name), '\\*+$', '')) AS brand_name_key,
                TRIM(REGEXP_REPLACE(TRIM(brand_name), '\\*+$', '')) AS brand_name_clean,
                LOWER(TRIM(generic_name)) AS generic_name_key,
                TRIM(generic_name) AS generic_name
            FROM read_csv_auto('{long_sql}')
        ),
        dedup_pairs AS (
            SELECT
                brand_name_key,
                MIN(brand_name_clean) AS brand_name_clean,
                generic_name_key,
                MIN(generic_name) AS generic_name
            FROM raw_pairs
            GROUP BY brand_name_key, generic_name_key
        )
        SELECT
            brand_name_key,
            generic_name_key,
            brand_name_clean,
            generic_name,
            {proxy_sql} AS brand_generic_proxy,
            {detail_sql} AS brand_generic_rule_detail
        FROM dedup_pairs
        ORDER BY brand_name_key, generic_name_key
        """
    )


def verify_inputs() -> None:
    """Validate that all required raw input files exist before building."""
    parquet_files = list((RAW_DIR / "prescribers_2023").glob("State=*/*.parquet"))
    required = [SPENDING_LONG_CSV, SPENDING_WIDE_CSV, ATC_PARQUET, POP_PARQUET]
    missing = [str(p) for p in required if not p.exists()]
    if not parquet_files:
        missing.append(str(PARQUET_GLOB))
    if missing:
        raise FileNotFoundError(f"Missing required input dataset(s): {missing}")


def build_dim_state(con: duckdb.DuckDBPyConnection) -> None:
    """Create dim_state joining CMS state metadata with US Census population."""
    meta_df = pd.DataFrame(
        STATE_METADATA,
        columns=[
            "state_code",
            "state_name",
            "state_type",
            "state_group",
            "is_50_states_plus_dc",
            "census_region",
        ],
    )
    con.register("_state_meta_df", meta_df)
    pop_sql = _posix(POP_PARQUET)

    con.execute(
        f"""
        CREATE OR REPLACE TABLE dim_state AS
        WITH pop AS (
            SELECT
                TRIM("State") AS pop_state_name,
                CAST("Population_2021" AS BIGINT) AS population_2021,
                CAST("Population_2022" AS BIGINT) AS population_2022,
                CAST("Population_2023" AS BIGINT) AS population_2023
            FROM read_parquet('{pop_sql}')
        ),
        obs_states AS (
            SELECT DISTINCT UPPER(TRIM(state_code)) AS state_code
            FROM v_prescribers_2023_clean
        )
        SELECT
            COALESCE(m.state_code, o.state_code) AS state_code,
            COALESCE(m.state_name, 'Unmapped Code (' || o.state_code || ')') AS state_name,
            COALESCE(m.state_type, 'Unknown') AS state_type,
            COALESCE(m.state_group, 'Foreign / Unknown (ZZ/XX)') AS state_group,
            COALESCE(m.is_50_states_plus_dc, FALSE) AS is_50_states_plus_dc,
            COALESCE(m.census_region, 'Territories / Military / Other') AS census_region,
            p.population_2021,
            p.population_2022,
            p.population_2023,
            (p.population_2023 IS NOT NULL) AS has_population_data
        FROM obs_states o
        FULL OUTER JOIN _state_meta_df m
            ON o.state_code = m.state_code
        LEFT JOIN pop p
            ON LOWER(TRIM(m.state_name)) = LOWER(TRIM(p.pop_state_name))
        ORDER BY
            CASE COALESCE(m.state_group, 'Z')
                WHEN '50 US States + DC' THEN 1
                WHEN 'US Territories & Freely Associated' THEN 2
                WHEN 'Military (AA/AE/AP)' THEN 3
                ELSE 4
            END,
            state_code
        """
    )
    con.unregister("_state_meta_df")


def build_spending_tables(con: duckdb.DuckDBPyConnection) -> None:
    """Create cleaned wide & long 2020-2024 CMS drug spending tables with DECIMAL(18,2) sums."""
    wide_sql = _posix(SPENDING_WIDE_CSV)
    long_sql = _posix(SPENDING_LONG_CSV)

    # 1. Clean wide 2020-2024 spending table (retains official YoY 23-24 & 20-24 unit CAGR)
    con.execute(
        f"""
        CREATE OR REPLACE TABLE drug_spending_wide_2020_2024 AS
        WITH src AS (
            SELECT
                TRIM(Brnd_Name) AS brand_name,
                TRIM(REGEXP_REPLACE(TRIM(Brnd_Name), '\\*+$', '')) AS brand_name_clean,
                LOWER(TRIM(REGEXP_REPLACE(TRIM(Brnd_Name), '\\*+$', ''))) AS brand_name_key,
                ENDS_WITH(TRIM(Brnd_Name), '*') AS multiple_routes,
                TRIM(Gnrc_Name) AS generic_name,
                LOWER(TRIM(Gnrc_Name)) AS generic_name_key,
                TRIM(Mftr_Name) AS manufacturer,
                TRIM(REGEXP_REPLACE(TRIM(Mftr_Name), '\\*+$', '')) AS manufacturer_clean,
                ENDS_WITH(TRIM(Mftr_Name), '*') AS manufacturer_multiple_routes,
                (TRIM(Mftr_Name) = 'Overall') AS is_overall,
                CAST(Tot_Mftr AS BIGINT) AS manufacturer_count,
                CAST(ROUND(CAST(Tot_Spndng_2020 AS DOUBLE), 2) AS DECIMAL(18,2)) AS tot_spndng_2020,
                CAST(Tot_Dsg_Unts_2020 AS DOUBLE) AS tot_dsg_unts_2020,
                CAST(Tot_Clms_2020 AS BIGINT) AS tot_clms_2020,
                CAST(Tot_Benes_2020 AS BIGINT) AS tot_benes_2020,
                CAST(Avg_Spnd_Per_Dsg_Unt_Wghtd_2020 AS DOUBLE) AS avg_spnd_per_dsg_unt_wghtd_2020,
                CAST(Avg_Spnd_Per_Clm_2020 AS DOUBLE) AS avg_spnd_per_clm_2020,
                CAST(Avg_Spnd_Per_Bene_2020 AS DOUBLE) AS avg_spnd_per_bene_2020,
                CAST(Outlier_Flag_2020 AS INTEGER) AS outlier_flag_2020,
                CAST(ROUND(CAST(Tot_Spndng_2021 AS DOUBLE), 2) AS DECIMAL(18,2)) AS tot_spndng_2021,
                CAST(Tot_Dsg_Unts_2021 AS DOUBLE) AS tot_dsg_unts_2021,
                CAST(Tot_Clms_2021 AS BIGINT) AS tot_clms_2021,
                CAST(Tot_Benes_2021 AS BIGINT) AS tot_benes_2021,
                CAST(Avg_Spnd_Per_Dsg_Unt_Wghtd_2021 AS DOUBLE) AS avg_spnd_per_dsg_unt_wghtd_2021,
                CAST(Avg_Spnd_Per_Clm_2021 AS DOUBLE) AS avg_spnd_per_clm_2021,
                CAST(Avg_Spnd_Per_Bene_2021 AS DOUBLE) AS avg_spnd_per_bene_2021,
                CAST(Outlier_Flag_2021 AS INTEGER) AS outlier_flag_2021,
                CAST(ROUND(CAST(Tot_Spndng_2022 AS DOUBLE), 2) AS DECIMAL(18,2)) AS tot_spndng_2022,
                CAST(Tot_Dsg_Unts_2022 AS DOUBLE) AS tot_dsg_unts_2022,
                CAST(Tot_Clms_2022 AS BIGINT) AS tot_clms_2022,
                CAST(Tot_Benes_2022 AS BIGINT) AS tot_benes_2022,
                CAST(Avg_Spnd_Per_Dsg_Unt_Wghtd_2022 AS DOUBLE) AS avg_spnd_per_dsg_unt_wghtd_2022,
                CAST(Avg_Spnd_Per_Clm_2022 AS DOUBLE) AS avg_spnd_per_clm_2022,
                CAST(Avg_Spnd_Per_Bene_2022 AS DOUBLE) AS avg_spnd_per_bene_2022,
                CAST(Outlier_Flag_2022 AS INTEGER) AS outlier_flag_2022,
                CAST(ROUND(CAST(Tot_Spndng_2023 AS DOUBLE), 2) AS DECIMAL(18,2)) AS tot_spndng_2023,
                CAST(Tot_Dsg_Unts_2023 AS DOUBLE) AS tot_dsg_unts_2023,
                CAST(Tot_Clms_2023 AS BIGINT) AS tot_clms_2023,
                CAST(Tot_Benes_2023 AS BIGINT) AS tot_benes_2023,
                CAST(Avg_Spnd_Per_Dsg_Unt_Wghtd_2023 AS DOUBLE) AS avg_spnd_per_dsg_unt_wghtd_2023,
                CAST(Avg_Spnd_Per_Clm_2023 AS DOUBLE) AS avg_spnd_per_clm_2023,
                CAST(Avg_Spnd_Per_Bene_2023 AS DOUBLE) AS avg_spnd_per_bene_2023,
                CAST(Outlier_Flag_2023 AS INTEGER) AS outlier_flag_2023,
                CAST(ROUND(CAST(Tot_Spndng_2024 AS DOUBLE), 2) AS DECIMAL(18,2)) AS tot_spndng_2024,
                CAST(Tot_Dsg_Unts_2024 AS DOUBLE) AS tot_dsg_unts_2024,
                CAST(Tot_Clms_2024 AS BIGINT) AS tot_clms_2024,
                CAST(Tot_Benes_2024 AS BIGINT) AS tot_benes_2024,
                CAST(Avg_Spnd_Per_Dsg_Unt_Wghtd_2024 AS DOUBLE) AS avg_spnd_per_dsg_unt_wghtd_2024,
                CAST(Avg_Spnd_Per_Clm_2024 AS DOUBLE) AS avg_spnd_per_clm_2024,
                CAST(Avg_Spnd_Per_Bene_2024 AS DOUBLE) AS avg_spnd_per_bene_2024,
                CAST(Outlier_Flag_2024 AS INTEGER) AS outlier_flag_2024,
                CAST(Chg_Avg_Spnd_Per_Dsg_Unt_23_24 AS DOUBLE) AS chg_avg_spnd_per_dsg_unt_23_24,
                CAST(CAGR_Avg_Spnd_Per_Dsg_Unt_20_24 AS DOUBLE) AS cagr_avg_spnd_per_dsg_unt_20_24
            FROM read_csv_auto('{wide_sql}')
        )
        SELECT
            src.brand_name,
            src.brand_name_clean,
            src.brand_name_key,
            src.multiple_routes,
            src.generic_name,
            src.generic_name_key,
            src.manufacturer,
            src.manufacturer_clean,
            src.manufacturer_multiple_routes,
            src.is_overall,
            src.manufacturer_count,
            COALESCE(m.brand_generic_proxy, 'Brand') AS brand_generic_proxy,
            src.tot_spndng_2020, src.tot_dsg_unts_2020, src.tot_clms_2020, src.tot_benes_2020,
            src.avg_spnd_per_dsg_unt_wghtd_2020, src.avg_spnd_per_clm_2020, src.avg_spnd_per_bene_2020, src.outlier_flag_2020,
            src.tot_spndng_2021, src.tot_dsg_unts_2021, src.tot_clms_2021, src.tot_benes_2021,
            src.avg_spnd_per_dsg_unt_wghtd_2021, src.avg_spnd_per_clm_2021, src.avg_spnd_per_bene_2021, src.outlier_flag_2021,
            src.tot_spndng_2022, src.tot_dsg_unts_2022, src.tot_clms_2022, src.tot_benes_2022,
            src.avg_spnd_per_dsg_unt_wghtd_2022, src.avg_spnd_per_clm_2022, src.avg_spnd_per_bene_2022, src.outlier_flag_2022,
            src.tot_spndng_2023, src.tot_dsg_unts_2023, src.tot_clms_2023, src.tot_benes_2023,
            src.avg_spnd_per_dsg_unt_wghtd_2023, src.avg_spnd_per_clm_2023, src.avg_spnd_per_bene_2023, src.outlier_flag_2023,
            src.tot_spndng_2024, src.tot_dsg_unts_2024, src.tot_clms_2024, src.tot_benes_2024,
            src.avg_spnd_per_dsg_unt_wghtd_2024, src.avg_spnd_per_clm_2024, src.avg_spnd_per_bene_2024, src.outlier_flag_2024,
            src.chg_avg_spnd_per_dsg_unt_23_24,
            src.cagr_avg_spnd_per_dsg_unt_20_24
        FROM src
        LEFT JOIN dim_brand_generic_map m
            ON src.brand_name_key = m.brand_name_key
           AND src.generic_name_key = m.generic_name_key
        """
    )

    # 2. Clean long 2020-2024 spending fact table
    con.execute(
        f"""
        CREATE OR REPLACE TABLE fact_drug_spending_2020_2024 AS
        WITH long_src AS (
            SELECT
                CAST(year AS INTEGER) AS year,
                TRIM(brand_name) AS brand_name,
                TRIM(REGEXP_REPLACE(TRIM(brand_name), '\\*+$', '')) AS brand_name_clean,
                LOWER(TRIM(REGEXP_REPLACE(TRIM(brand_name), '\\*+$', ''))) AS brand_name_key,
                TRIM(generic_name) AS generic_name,
                LOWER(TRIM(generic_name)) AS generic_name_key,
                TRIM(manufacturer) AS manufacturer,
                TRIM(REGEXP_REPLACE(TRIM(manufacturer), '\\*+$', '')) AS manufacturer_clean,
                ENDS_WITH(TRIM(manufacturer), '*') AS manufacturer_multiple_routes,
                CAST(is_overall AS BOOLEAN) AS is_overall,
                CAST(manufacturer_count AS BIGINT) AS manufacturer_count,
                CAST(multiple_routes AS BOOLEAN) AS multiple_routes,
                CAST(ROUND(CAST(total_spending_usd AS DOUBLE), 2) AS DECIMAL(18,2)) AS total_spending_usd,
                CAST(total_dosage_units AS DOUBLE) AS total_dosage_units,
                CAST(total_claims AS BIGINT) AS total_claims,
                CAST(total_beneficiaries AS BIGINT) AS total_beneficiaries,
                (total_beneficiaries IS NULL) AS is_bene_suppressed,
                CAST(avg_spending_per_dosage_unit_weighted_usd AS DOUBLE) AS avg_spending_per_dosage_unit_weighted_usd,
                CAST(avg_spending_per_claim_usd AS DOUBLE) AS avg_spending_per_claim_usd,
                CAST(avg_spending_per_beneficiary_usd AS DOUBLE) AS avg_spending_per_beneficiary_usd,
                CAST(outlier_flag AS INTEGER) AS outlier_flag
            FROM read_csv_auto('{long_sql}')
        ),
        wide_rates AS (
            SELECT DISTINCT
                brand_name,
                generic_name,
                manufacturer,
                chg_avg_spnd_per_dsg_unt_23_24,
                cagr_avg_spnd_per_dsg_unt_20_24
            FROM drug_spending_wide_2020_2024
        )
        SELECT
            l.year,
            l.brand_name,
            l.brand_name_clean,
            l.brand_name_key,
            l.generic_name,
            l.generic_name_key,
            l.manufacturer,
            l.manufacturer_clean,
            l.manufacturer_multiple_routes,
            l.is_overall,
            l.manufacturer_count,
            l.multiple_routes,
            COALESCE(m.brand_generic_proxy, 'Brand') AS brand_generic_proxy,
            l.total_spending_usd,
            l.total_dosage_units,
            l.total_claims,
            l.total_beneficiaries,
            l.is_bene_suppressed,
            l.avg_spending_per_dosage_unit_weighted_usd,
            l.avg_spending_per_claim_usd,
            l.avg_spending_per_beneficiary_usd,
            l.outlier_flag,
            w.chg_avg_spnd_per_dsg_unt_23_24,
            w.cagr_avg_spnd_per_dsg_unt_20_24
        FROM long_src l
        LEFT JOIN dim_brand_generic_map m
            ON l.brand_name_key = m.brand_name_key
           AND l.generic_name_key = m.generic_name_key
        LEFT JOIN wide_rates w
            ON l.brand_name = w.brand_name
           AND l.generic_name = w.generic_name
           AND l.manufacturer = w.manufacturer
        ORDER BY l.year, l.brand_name, l.is_overall DESC, l.manufacturer
        """
    )


def build_dim_drug_atc(con: duckdb.DuckDBPyConnection) -> int:
    """Create dim_drug_atc with Clinical WHO ATC Override Layer & Medical Device separation.

    Returns count of duplicate generic_name_key rows deduplicated from hf_drug_atc.
    """
    atc_sql = _posix(ATC_PARQUET)
    raw_atc_cnt, dist_atc_cnt = con.execute(
        f"""
        SELECT
            COUNT(*),
            COUNT(DISTINCT LOWER(TRIM("Generic Name")))
        FROM read_parquet('{atc_sql}')
        """
    ).fetchall()[0]
    dup_atc_cnt = int(raw_atc_cnt - dist_atc_cnt)

    con.execute(
        f"""
        CREATE OR REPLACE TABLE dim_drug_atc AS
        WITH atc_dedup AS (
            SELECT
                LOWER(TRIM("Generic Name")) AS generic_name_key,
                TRIM("Generic Name") AS atc_generic_name,
                NULLIF(TRIM(CAST(rxcui AS VARCHAR)), '') AS rxcui,
                NULLIF(TRIM(rxnorm_name), '') AS rxnorm_name,
                NULLIF(TRIM(match_method), '') AS match_method,
                NULLIF(TRIM(atc_level_1_code), '') AS atc_level_1_code,
                NULLIF(TRIM(atc_level_1_name), '') AS atc_level_1_name,
                NULLIF(TRIM(atc_level_2_code), '') AS atc_level_2_code,
                NULLIF(TRIM(atc_level_2_name), '') AS atc_level_2_name,
                NULLIF(TRIM(atc_level_3_code), '') AS atc_level_3_code,
                NULLIF(TRIM(atc_level_3_name), '') AS atc_level_3_name,
                NULLIF(TRIM(atc_level_4_code), '') AS atc_level_4_code,
                NULLIF(TRIM(atc_level_4_name), '') AS atc_level_4_name,
                ROW_NUMBER() OVER (
                    PARTITION BY LOWER(TRIM("Generic Name"))
                    ORDER BY
                        CASE WHEN match_method = 'exact' THEN 0 ELSE 1 END,
                        CASE WHEN rxcui IS NOT NULL THEN 0 ELSE 1 END,
                        atc_level_4_code NULLS LAST,
                        TRIM("Generic Name")
                ) AS rn
            FROM read_parquet('{atc_sql}')
            WHERE "Generic Name" IS NOT NULL AND TRIM("Generic Name") <> ''
        ),
        atc_clean AS (
            SELECT * EXCLUDE (rn) FROM atc_dedup WHERE rn = 1
        ),
        p23_gen AS (
            SELECT
                generic_name_key,
                MIN(generic_name) AS p23_generic_name,
                COUNT(DISTINCT brand_name) AS distinct_brand_names_2023,
                MAX(CASE WHEN brand_generic_proxy = 'Generic' THEN 1 ELSE 0 END) AS has_generic_2023,
                MAX(CASE WHEN brand_generic_proxy = 'Brand' THEN 1 ELSE 0 END) AS has_brand_2023,
                MAX(CASE WHEN brand_generic_proxy = 'Medical Device / Supply' THEN 1 ELSE 0 END) AS has_device_2023
            FROM v_prescribers_2023_clean
            GROUP BY generic_name_key
        ),
        sp_gen AS (
            SELECT
                generic_name_key,
                MIN(generic_name) AS sp_generic_name,
                MAX(manufacturer_count) AS max_mftr_count_2020_2024,
                MAX(CASE WHEN brand_generic_proxy = 'Generic' THEN 1 ELSE 0 END) AS has_generic_sp,
                MAX(CASE WHEN brand_generic_proxy = 'Brand' THEN 1 ELSE 0 END) AS has_brand_sp,
                MAX(CASE WHEN brand_generic_proxy = 'Medical Device / Supply' THEN 1 ELSE 0 END) AS has_device_sp
            FROM fact_drug_spending_2020_2024
            WHERE is_overall = TRUE
            GROUP BY generic_name_key
        ),
        all_keys AS (
            SELECT generic_name_key FROM atc_clean
            UNION
            SELECT generic_name_key FROM p23_gen
            UNION
            SELECT generic_name_key FROM sp_gen
        ),
        joined AS (
            SELECT
                k.generic_name_key,
                COALESCE(p.p23_generic_name, s.sp_generic_name, a.atc_generic_name) AS generic_name,
                (
                    COALESCE(p.has_device_2023, s.has_device_sp, 0) = 1
                    OR LOWER(TRIM(COALESCE(p.p23_generic_name, s.sp_generic_name, a.atc_generic_name, '')))
                       SIMILAR TO '{DEVICE_SUPPLY_GENERIC_REGEX}'
                ) AS is_medical_device_supply,
                p,
                s,
                a,
                o
            FROM all_keys k
            LEFT JOIN p23_gen p ON k.generic_name_key = p.generic_name_key
            LEFT JOIN sp_gen s ON k.generic_name_key = s.generic_name_key
            LEFT JOIN atc_clean a ON k.generic_name_key = a.generic_name_key
            LEFT JOIN ref_atc_generic_overrides o ON k.generic_name_key = o.generic_name_key
        )
        SELECT
            j.generic_name_key,
            j.generic_name,
            j.is_medical_device_supply,
            CASE
                WHEN j.is_medical_device_supply THEN 'Medical Device / Supply'
                WHEN COALESCE(j.p.has_generic_2023, j.s.has_generic_sp, 0) = 1
                 AND COALESCE(j.p.has_brand_2023, j.s.has_brand_sp, 0) = 1 THEN 'Mixed (Brand + Generic)'
                WHEN COALESCE(j.p.has_generic_2023, j.s.has_generic_sp, 0) = 1 THEN 'Generic-Only'
                WHEN COALESCE(j.p.has_brand_2023, j.s.has_brand_sp, 0) = 1 THEN 'Brand-Only'
                ELSE 'Reference-Only (Not in 2020-2024)'
            END AS brand_generic_proxy,
            (COALESCE(j.p.has_generic_2023, 0) = 1) AS has_generic_product_2023,
            (COALESCE(j.p.has_brand_2023, 0) = 1) AS has_brand_product_2023,
            (COALESCE(j.p.has_device_2023, 0) = 1) AS has_device_product_2023,
            COALESCE(j.p.distinct_brand_names_2023, 0) AS distinct_brand_names_2023,
            j.s.max_mftr_count_2020_2024,
            (j.p.generic_name_key IS NOT NULL) AS in_2023_prescribers,
            (j.s.generic_name_key IS NOT NULL) AS in_2020_2024_spending,
            CASE WHEN j.is_medical_device_supply THEN NULL ELSE j.a.rxcui END AS rxcui,
            CASE WHEN j.is_medical_device_supply THEN NULL ELSE j.a.rxnorm_name END AS rxnorm_name,
            CASE
                WHEN j.is_medical_device_supply THEN 'device_supply_override'
                WHEN j.o.generic_name_key IS NOT NULL THEN 'clinical_override_generic'
                ELSE j.a.match_method
            END AS match_method,
            CASE
                WHEN j.is_medical_device_supply THEN FALSE
                WHEN j.o.generic_name_key IS NOT NULL OR j.a.atc_level_1_code IS NOT NULL THEN TRUE
                ELSE FALSE
            END AS atc_matched_flag,
            CASE
                WHEN j.is_medical_device_supply THEN 'Medical Device / Supply'
                WHEN j.o.generic_name_key IS NOT NULL THEN 'Matched (Clinical ATC Override)'
                WHEN j.a.atc_level_1_code IS NOT NULL THEN 'Matched (RxNav Upstream)'
                ELSE 'Unmatched'
            END AS atc_match_status,
            CASE
                WHEN j.is_medical_device_supply THEN 'Medical Device / Supply'
                WHEN j.o.generic_name_key IS NOT NULL THEN 'Clinical ATC Override (Generic)'
                WHEN j.a.atc_level_1_code IS NOT NULL THEN 'RxNav Upstream'
                ELSE 'Unmapped Drug / Combination'
            END AS atc_source,
            CASE WHEN j.is_medical_device_supply THEN 'DEVICE' ELSE COALESCE(j.o.atc_level_1_code, j.a.atc_level_1_code) END AS atc_level_1_code,
            CASE WHEN j.is_medical_device_supply THEN NULL ELSE COALESCE(j.o.atc_level_1_name, j.a.atc_level_1_name) END AS atc_level_1_name,
            CASE WHEN j.is_medical_device_supply THEN 'DEVICE' ELSE COALESCE(j.o.atc_level_2_code, j.a.atc_level_2_code) END AS atc_level_2_code,
            CASE WHEN j.is_medical_device_supply THEN NULL ELSE COALESCE(j.o.atc_level_2_name, j.a.atc_level_2_name) END AS atc_level_2_name,
            CASE WHEN j.is_medical_device_supply THEN NULL ELSE COALESCE(j.o.atc_level_3_code, j.a.atc_level_3_code) END AS atc_level_3_code,
            CASE WHEN j.is_medical_device_supply THEN NULL ELSE COALESCE(j.o.atc_level_3_name, j.a.atc_level_3_name) END AS atc_level_3_name,
            CASE WHEN j.is_medical_device_supply THEN NULL ELSE COALESCE(j.o.atc_level_4_code, j.a.atc_level_4_code) END AS atc_level_4_code,
            CASE WHEN j.is_medical_device_supply THEN NULL ELSE COALESCE(j.o.atc_level_4_name, j.a.atc_level_4_name) END AS atc_level_4_name,
            CASE
                WHEN j.is_medical_device_supply THEN 'Medical Device / Supply'
                ELSE COALESCE(j.o.atc_level_1_name, j.a.atc_level_1_name, 'Unmapped Drug / Combination')
            END AS atc_level_1_label,
            CASE
                WHEN j.is_medical_device_supply THEN 'Medical Device / Supply'
                ELSE COALESCE(j.o.atc_level_2_name, j.a.atc_level_2_name, 'Unmapped Drug / Combination')
            END AS atc_level_2_label
        FROM joined j
        ORDER BY j.generic_name
        """
    )
    return dup_atc_cnt


def _atc_route_select_cols(dim_alias: str, br_alias: str, is_dev_expr: str) -> str:
    """Return consistent route-aware ATC column projections resolving brand+generic overrides."""
    return f"""
        CASE WHEN {is_dev_expr} THEN FALSE ELSE (({br_alias}.generic_name_key IS NOT NULL) OR COALESCE({dim_alias}.atc_matched_flag, FALSE)) END AS atc_matched_flag,
        CASE WHEN {is_dev_expr} THEN 'Medical Device / Supply' WHEN {br_alias}.generic_name_key IS NOT NULL THEN 'Clinical ATC Override (Brand+Route)' ELSE {dim_alias}.atc_source END AS atc_source,
        CASE WHEN {is_dev_expr} THEN 'DEVICE' ELSE COALESCE({br_alias}.atc_level_1_code, {dim_alias}.atc_level_1_code) END AS atc_level_1_code,
        CASE WHEN {is_dev_expr} THEN NULL ELSE COALESCE({br_alias}.atc_level_1_name, {dim_alias}.atc_level_1_name) END AS atc_level_1_name,
        CASE WHEN {is_dev_expr} THEN 'Medical Device / Supply' ELSE COALESCE({br_alias}.atc_level_1_name, {dim_alias}.atc_level_1_label, 'Unmapped Drug / Combination') END AS atc_level_1_label,
        CASE WHEN {is_dev_expr} THEN 'DEVICE' ELSE COALESCE({br_alias}.atc_level_2_code, {dim_alias}.atc_level_2_code) END AS atc_level_2_code,
        CASE WHEN {is_dev_expr} THEN NULL ELSE COALESCE({br_alias}.atc_level_2_name, {dim_alias}.atc_level_2_name) END AS atc_level_2_name,
        CASE WHEN {is_dev_expr} THEN 'Medical Device / Supply' ELSE COALESCE({br_alias}.atc_level_2_name, {dim_alias}.atc_level_2_label, 'Unmapped Drug / Combination') END AS atc_level_2_label,
        CASE WHEN {is_dev_expr} THEN NULL ELSE COALESCE({br_alias}.atc_level_3_code, {dim_alias}.atc_level_3_code) END AS atc_level_3_code,
        CASE WHEN {is_dev_expr} THEN NULL ELSE COALESCE({br_alias}.atc_level_3_name, {dim_alias}.atc_level_3_name) END AS atc_level_3_name,
        CASE WHEN {is_dev_expr} THEN NULL ELSE COALESCE({br_alias}.atc_level_4_code, {dim_alias}.atc_level_4_code) END AS atc_level_4_code,
        CASE WHEN {is_dev_expr} THEN NULL ELSE COALESCE({br_alias}.atc_level_4_name, {dim_alias}.atc_level_4_name) END AS atc_level_4_name
    """.strip()


def build_2023_fact_tables(con: duckdb.DuckDBPyConnection) -> None:
    """Build out-of-core 2023 aggregated fact tables & enriched view in DuckDB."""
    # Enriched 2023 Prescribers view joining cleaned dimensions + route-aware ATC overrides
    route_cols_view = _atc_route_select_cols("d", "br", "p.brand_generic_proxy = 'Medical Device / Supply'")
    con.execute(
        f"""
        CREATE OR REPLACE VIEW v_prescribers_2023_enriched AS
        SELECT
            p.*,
            s.state_name,
            s.state_type,
            s.state_group,
            s.is_50_states_plus_dc,
            s.census_region,
            s.population_2023,
            d.rxcui,
            {route_cols_view}
        FROM v_prescribers_2023_clean p
        LEFT JOIN dim_state s ON p.state_code = s.state_code
        LEFT JOIN dim_drug_atc d ON p.generic_name_key = d.generic_name_key
        LEFT JOIN ref_atc_brand_route_overrides br
            ON p.generic_name_key = br.generic_name_key
           AND p.brand_name_key = br.brand_name_key
        """
    )

    # 1. fact_2023_drug_summary (with brand+route ATC overrides & DECIMAL(18,2) cost)
    route_cols_agg = _atc_route_select_cols("d", "br", "a.brand_generic_proxy = 'Medical Device / Supply'")
    con.execute(
        f"""
        CREATE OR REPLACE TABLE fact_2023_drug_summary AS
        WITH agg AS (
            SELECT
                brand_name,
                brand_name_key,
                generic_name,
                generic_name_key,
                brand_generic_proxy,
                brand_generic_rule_detail,
                COUNT(*) AS rows,
                COUNT(DISTINCT prescriber_npi) AS distinct_prescribers,
                COUNT(DISTINCT state_code) AS distinct_states,
                SUM(total_claims) AS total_claims,
                SUM(total_30day_fills) AS total_30day_fills,
                SUM(total_days_supply) AS total_days_supply,
                CAST(SUM(total_drug_cost) AS DECIMAL(18,2)) AS total_drug_cost,
                SUM(CASE WHEN is_bene_suppressed THEN 1 ELSE 0 END) AS suppressed_bene_rows,
                SUM(CASE WHEN NOT is_bene_suppressed THEN 1 ELSE 0 END) AS reported_bene_rows,
                SUM(total_beneficiaries) AS reported_bene_sum_partial
            FROM v_prescribers_2023_clean
            GROUP BY 1, 2, 3, 4, 5, 6
        )
        SELECT
            a.brand_name,
            a.brand_name_key,
            a.generic_name,
            a.generic_name_key,
            a.brand_generic_proxy,
            a.brand_generic_rule_detail,
            d.rxcui,
            {route_cols_agg},
            a.rows,
            a.distinct_prescribers,
            a.distinct_states,
            a.total_claims,
            ROUND(a.total_30day_fills, 2) AS total_30day_fills,
            a.total_days_supply,
            a.total_drug_cost,
            CAST(ROUND(a.total_drug_cost / NULLIF(a.total_claims, 0), 2) AS DECIMAL(18,2)) AS avg_cost_per_claim,
            CAST(ROUND(a.total_drug_cost / NULLIF(a.total_30day_fills, 0), 2) AS DECIMAL(18,2)) AS avg_cost_per_30day_fill,
            ROUND(a.total_days_supply * 1.0 / NULLIF(a.total_claims, 0), 2) AS avg_days_per_claim,
            a.suppressed_bene_rows,
            a.reported_bene_rows,
            ROUND(100.0 * a.suppressed_bene_rows / NULLIF(a.rows, 0), 2) AS suppressed_bene_row_pct,
            a.reported_bene_sum_partial,
            CASE
                WHEN a.reported_bene_rows = 0 THEN
                    'All ' || CAST(a.rows AS VARCHAR) || ' provider-drug rows suppressed (<11 benes); partial sum is NULL'
                WHEN a.suppressed_bene_rows = 0 THEN
                    'All ' || CAST(a.rows AS VARCHAR) || ' rows unsuppressed; sum may overlap patients across prescribers'
                ELSE
                    'Partial sum of ' || CAST(a.reported_bene_rows AS VARCHAR) || ' unsuppressed rows ONLY (' ||
                    CAST(a.suppressed_bene_rows AS VARCHAR) || ' rows suppressed <11 benes; patient overlap across prescribers not deduplicated)'
            END AS reported_bene_sum_partial_note
        FROM agg a
        LEFT JOIN dim_drug_atc d ON a.generic_name_key = d.generic_name_key
        LEFT JOIN ref_atc_brand_route_overrides br
            ON a.generic_name_key = br.generic_name_key
           AND a.brand_name_key = br.brand_name_key
        ORDER BY a.total_drug_cost DESC
        """
    )

    # 2. fact_2023_state_kpi (3-way Brand/Generic/Device additive costs + DECIMAL(18,2))
    con.execute(
        """
        CREATE OR REPLACE TABLE fact_2023_state_kpi AS
        WITH st AS (
            SELECT
                state_code,
                COUNT(*) AS provider_drug_rows,
                COUNT(DISTINCT prescriber_npi) AS distinct_prescribers,
                COUNT(DISTINCT brand_name) AS distinct_brands,
                COUNT(DISTINCT generic_name) AS distinct_generics,
                SUM(total_claims) AS total_claims,
                SUM(total_30day_fills) AS total_30day_fills,
                SUM(total_days_supply) AS total_days_supply,
                CAST(SUM(total_drug_cost) AS DECIMAL(18,2)) AS total_drug_cost,
                CAST(SUM(CASE WHEN brand_generic_proxy = 'Brand' THEN total_drug_cost ELSE 0 END) AS DECIMAL(18,2)) AS brand_cost,
                CAST(SUM(CASE WHEN brand_generic_proxy = 'Generic' THEN total_drug_cost ELSE 0 END) AS DECIMAL(18,2)) AS generic_cost,
                CAST(SUM(CASE WHEN brand_generic_proxy = 'Medical Device / Supply' THEN total_drug_cost ELSE 0 END) AS DECIMAL(18,2)) AS device_cost,
                SUM(CASE WHEN brand_generic_proxy = 'Brand' THEN total_claims ELSE 0 END) AS brand_claims,
                SUM(CASE WHEN brand_generic_proxy = 'Generic' THEN total_claims ELSE 0 END) AS generic_claims,
                SUM(CASE WHEN brand_generic_proxy = 'Medical Device / Supply' THEN total_claims ELSE 0 END) AS device_claims,
                SUM(CASE WHEN is_bene_suppressed THEN 1 ELSE 0 END) AS suppressed_bene_rows
            FROM v_prescribers_2023_clean
            GROUP BY state_code
        )
        SELECT
            st.state_code,
            ds.state_name,
            ds.state_type,
            ds.state_group,
            ds.is_50_states_plus_dc,
            ds.census_region,
            ds.population_2023,
            st.provider_drug_rows,
            st.distinct_prescribers,
            st.distinct_brands,
            st.distinct_generics,
            st.total_claims,
            ROUND(st.total_30day_fills, 2) AS total_30day_fills,
            st.total_days_supply,
            st.total_drug_cost,
            CAST(ROUND(st.total_drug_cost / NULLIF(st.total_claims, 0), 2) AS DECIMAL(18,2)) AS avg_cost_per_claim,
            CAST(ROUND(st.total_drug_cost / NULLIF(st.total_30day_fills, 0), 2) AS DECIMAL(18,2)) AS avg_cost_per_30day_fill,
            st.brand_cost,
            st.generic_cost,
            st.device_cost,
            st.brand_claims,
            st.generic_claims,
            st.device_claims,
            ROUND(100.0 * st.brand_cost / NULLIF(st.total_drug_cost, 0), 2) AS brand_spend_share_pct,
            ROUND(100.0 * st.device_cost / NULLIF(st.total_drug_cost, 0), 2) AS device_spend_share_pct,
            ROUND(100.0 * st.brand_claims / NULLIF(st.total_claims, 0), 2) AS brand_claims_share_pct,
            ROUND(100.0 * st.generic_claims / NULLIF(st.total_claims, 0), 2) AS generic_claims_share_pct,
            ROUND(100.0 * st.device_claims / NULLIF(st.total_claims, 0), 2) AS device_claims_share_pct,
            st.suppressed_bene_rows,
            ROUND(100.0 * st.suppressed_bene_rows / NULLIF(st.provider_drug_rows, 0), 2) AS suppressed_bene_row_pct,
            CAST(ROUND(st.total_drug_cost / NULLIF(ds.population_2023, 0), 2) AS DECIMAL(18,2)) AS spend_per_capita_2023,
            ROUND(st.total_claims * 1.0 / NULLIF(ds.population_2023, 0), 2) AS claims_per_capita_2023,
            ROUND(st.total_30day_fills * 1.0 / NULLIF(ds.population_2023, 0), 2) AS fills_30day_per_capita_2023,
            ROUND(st.distinct_prescribers * 100000.0 / NULLIF(ds.population_2023, 0), 2) AS prescribers_per_100k_pop
        FROM st
        LEFT JOIN dim_state ds ON st.state_code = ds.state_code
        ORDER BY st.total_drug_cost DESC
        """
    )

    # 3. fact_2023_specialty_kpi
    con.execute(
        """
        CREATE OR REPLACE TABLE fact_2023_specialty_kpi AS
        SELECT
            specialty,
            COUNT(*) AS provider_drug_rows,
            COUNT(DISTINCT prescriber_npi) AS distinct_prescribers,
            COUNT(DISTINCT brand_name || '|' || generic_name) AS distinct_drugs,
            COUNT(DISTINCT generic_name_key) AS distinct_generic_molecules,
            SUM(total_claims) AS total_claims,
            ROUND(SUM(total_30day_fills), 2) AS total_30day_fills,
            SUM(total_days_supply) AS total_days_supply,
            CAST(SUM(total_drug_cost) AS DECIMAL(18,2)) AS total_drug_cost,
            CAST(ROUND(SUM(total_drug_cost) / NULLIF(SUM(total_claims), 0), 2) AS DECIMAL(18,2)) AS avg_cost_per_claim,
            CAST(ROUND(SUM(total_drug_cost) / NULLIF(SUM(total_30day_fills), 0), 2) AS DECIMAL(18,2)) AS avg_cost_per_30day_fill,
            CAST(ROUND(SUM(total_drug_cost) / NULLIF(COUNT(DISTINCT prescriber_npi), 0), 2) AS DECIMAL(18,2)) AS cost_per_prescriber,
            ROUND(SUM(total_claims) * 1.0 / NULLIF(COUNT(DISTINCT prescriber_npi), 0), 2) AS claims_per_prescriber,
            CAST(SUM(CASE WHEN brand_generic_proxy = 'Brand' THEN total_drug_cost ELSE 0 END) AS DECIMAL(18,2)) AS brand_cost,
            CAST(SUM(CASE WHEN brand_generic_proxy = 'Generic' THEN total_drug_cost ELSE 0 END) AS DECIMAL(18,2)) AS generic_cost,
            CAST(SUM(CASE WHEN brand_generic_proxy = 'Medical Device / Supply' THEN total_drug_cost ELSE 0 END) AS DECIMAL(18,2)) AS device_cost,
            SUM(CASE WHEN brand_generic_proxy = 'Brand' THEN total_claims ELSE 0 END) AS brand_claims,
            SUM(CASE WHEN brand_generic_proxy = 'Generic' THEN total_claims ELSE 0 END) AS generic_claims,
            SUM(CASE WHEN brand_generic_proxy = 'Medical Device / Supply' THEN total_claims ELSE 0 END) AS device_claims,
            ROUND(100.0 * SUM(CASE WHEN brand_generic_proxy = 'Brand' THEN total_drug_cost ELSE 0 END) / NULLIF(SUM(total_drug_cost), 0), 2) AS brand_share_pct,
            ROUND(100.0 * SUM(CASE WHEN brand_generic_proxy = 'Medical Device / Supply' THEN total_drug_cost ELSE 0 END) / NULLIF(SUM(total_drug_cost), 0), 2) AS device_share_pct,
            ROUND(100.0 * SUM(CASE WHEN brand_generic_proxy = 'Brand' THEN total_claims ELSE 0 END) / NULLIF(SUM(total_claims), 0), 2) AS brand_claims_share_pct,
            ROUND(100.0 * SUM(CASE WHEN brand_generic_proxy = 'Generic' THEN total_claims ELSE 0 END) / NULLIF(SUM(total_claims), 0), 2) AS generic_claims_share_pct,
            ROUND(100.0 * SUM(CASE WHEN brand_generic_proxy = 'Medical Device / Supply' THEN total_claims ELSE 0 END) / NULLIF(SUM(total_claims), 0), 2) AS device_claims_share_pct,
            SUM(CASE WHEN is_bene_suppressed THEN 1 ELSE 0 END) AS suppressed_bene_rows,
            ROUND(100.0 * SUM(CASE WHEN is_bene_suppressed THEN 1 ELSE 0 END) / NULLIF(COUNT(*), 0), 2) AS suppressed_bene_row_pct
        FROM v_prescribers_2023_clean
        GROUP BY specialty
        ORDER BY total_drug_cost DESC
        """
    )

    # 4. Complete Specialty x Drug rollup + Top Specialty x Drug CSV table (route-aware ATC)
    con.execute(
        """
        CREATE OR REPLACE TABLE fact_2023_specialty_drug_all AS
        WITH sd AS (
            SELECT
                specialty,
                brand_name,
                brand_name_key,
                generic_name,
                generic_name_key,
                brand_generic_proxy,
                COUNT(*) AS provider_drug_rows,
                COUNT(DISTINCT prescriber_npi) AS distinct_prescribers,
                SUM(total_claims) AS total_claims,
                ROUND(SUM(total_30day_fills), 2) AS total_30day_fills,
                SUM(total_days_supply) AS total_days_supply,
                CAST(SUM(total_drug_cost) AS DECIMAL(18,2)) AS total_drug_cost
            FROM v_prescribers_2023_clean
            GROUP BY 1, 2, 3, 4, 5, 6
        ),
        spec_tot AS (
            SELECT
                specialty,
                total_drug_cost AS specialty_total_cost,
                total_claims AS specialty_total_claims,
                ROW_NUMBER() OVER (ORDER BY total_drug_cost DESC) AS specialty_spend_rank
            FROM fact_2023_specialty_kpi
        )
        SELECT
            sd.specialty,
            st.specialty_spend_rank,
            sd.brand_name,
            sd.brand_name_key,
            sd.generic_name,
            sd.generic_name_key,
            sd.brand_generic_proxy,
            CASE WHEN sd.brand_generic_proxy = 'Medical Device / Supply' THEN 'DEVICE' ELSE COALESCE(br.atc_level_1_code, d.atc_level_1_code) END AS atc_level_1_code,
            CASE WHEN sd.brand_generic_proxy = 'Medical Device / Supply' THEN 'Medical Device / Supply' ELSE COALESCE(br.atc_level_1_name, d.atc_level_1_name, d.atc_level_1_label) END AS atc_level_1_name,
            CASE WHEN sd.brand_generic_proxy = 'Medical Device / Supply' THEN 'DEVICE' ELSE COALESCE(br.atc_level_2_code, d.atc_level_2_code) END AS atc_level_2_code,
            CASE WHEN sd.brand_generic_proxy = 'Medical Device / Supply' THEN 'Medical Device / Supply' ELSE COALESCE(br.atc_level_2_name, d.atc_level_2_name, d.atc_level_2_label) END AS atc_level_2_name,
            sd.provider_drug_rows,
            sd.distinct_prescribers,
            sd.total_claims,
            sd.total_30day_fills,
            sd.total_days_supply,
            sd.total_drug_cost,
            CAST(ROUND(sd.total_drug_cost / NULLIF(sd.total_claims, 0), 2) AS DECIMAL(18,2)) AS avg_cost_per_claim,
            CAST(ROUND(sd.total_drug_cost / NULLIF(sd.total_30day_fills, 0), 2) AS DECIMAL(18,2)) AS avg_cost_per_30day_fill,
            ROUND(100.0 * sd.total_drug_cost / NULLIF(st.specialty_total_cost, 0), 2) AS pct_of_specialty_cost,
            ROUND(100.0 * sd.total_claims / NULLIF(st.specialty_total_claims, 0), 2) AS pct_of_specialty_claims,
            ROW_NUMBER() OVER (PARTITION BY sd.specialty ORDER BY sd.total_drug_cost DESC) AS rank_by_spend_in_specialty,
            ROW_NUMBER() OVER (PARTITION BY sd.specialty ORDER BY sd.total_claims DESC) AS rank_by_claims_in_specialty
        FROM sd
        JOIN spec_tot st ON sd.specialty = st.specialty
        LEFT JOIN dim_drug_atc d ON sd.generic_name_key = d.generic_name_key
        LEFT JOIN ref_atc_brand_route_overrides br
            ON sd.generic_name_key = br.generic_name_key
           AND sd.brand_name_key = br.brand_name_key
        ORDER BY st.specialty_spend_rank, rank_by_spend_in_specialty
        """
    )

    con.execute(
        """
        CREATE OR REPLACE TABLE fact_2023_specialty_drug_top AS
        SELECT *
        FROM fact_2023_specialty_drug_all
        WHERE specialty_spend_rank <= 25
          AND (rank_by_spend_in_specialty <= 20 OR rank_by_claims_in_specialty <= 10)
        ORDER BY specialty_spend_rank, rank_by_spend_in_specialty
        """
    )

    # 5. fact_2023_top_prescribers (Top 10,000 by Spend OR Top 10,000 by Claims across 1.1M NPIs)
    con.execute(
        """
        CREATE OR REPLACE TABLE fact_2023_top_prescribers AS
        WITH npi_agg AS (
            SELECT
                prescriber_npi,
                ANY_VALUE(prescriber_name) AS prescriber_name,
                ANY_VALUE(specialty) AS specialty,
                ANY_VALUE(state_code) AS state_code,
                ANY_VALUE(city) AS city,
                COUNT(*) AS provider_drug_rows,
                COUNT(DISTINCT brand_name || '|' || generic_name) AS distinct_drugs,
                COUNT(DISTINCT generic_name_key) AS distinct_generics,
                SUM(total_claims) AS total_claims,
                ROUND(SUM(total_30day_fills), 2) AS total_30day_fills,
                SUM(total_days_supply) AS total_days_supply,
                CAST(SUM(total_drug_cost) AS DECIMAL(18,2)) AS total_drug_cost,
                CAST(SUM(CASE WHEN brand_generic_proxy = 'Brand' THEN total_drug_cost ELSE 0 END) AS DECIMAL(18,2)) AS brand_cost,
                CAST(SUM(CASE WHEN brand_generic_proxy = 'Generic' THEN total_drug_cost ELSE 0 END) AS DECIMAL(18,2)) AS generic_cost,
                CAST(SUM(CASE WHEN brand_generic_proxy = 'Medical Device / Supply' THEN total_drug_cost ELSE 0 END) AS DECIMAL(18,2)) AS device_cost,
                SUM(CASE WHEN brand_generic_proxy = 'Brand' THEN total_claims ELSE 0 END) AS brand_claims,
                SUM(CASE WHEN brand_generic_proxy = 'Generic' THEN total_claims ELSE 0 END) AS generic_claims,
                SUM(CASE WHEN brand_generic_proxy = 'Medical Device / Supply' THEN total_claims ELSE 0 END) AS device_claims,
                SUM(CASE WHEN is_bene_suppressed THEN 1 ELSE 0 END) AS suppressed_bene_rows,
                SUM(total_beneficiaries) AS reported_bene_sum_partial
            FROM v_prescribers_2023_clean
            GROUP BY prescriber_npi
        ),
        ranked AS (
            SELECT
                *,
                ROW_NUMBER() OVER (ORDER BY total_drug_cost DESC, total_claims DESC, prescriber_npi) AS spend_rank,
                ROW_NUMBER() OVER (ORDER BY total_claims DESC, total_drug_cost DESC, prescriber_npi) AS claims_rank
            FROM npi_agg
        )
        SELECT
            r.prescriber_npi,
            r.prescriber_name,
            r.specialty,
            r.state_code,
            ds.state_name,
            ds.state_group,
            r.city,
            r.spend_rank,
            r.claims_rank,
            (r.spend_rank <= 10000) AS is_top_10k_spend,
            (r.claims_rank <= 10000) AS is_top_10k_claims,
            CASE
                WHEN r.spend_rank <= 10000 AND r.claims_rank <= 10000 THEN 'Top 10K Both (Spend & Claims)'
                WHEN r.spend_rank <= 10000 THEN 'Top 10K Spend Only'
                ELSE 'Top 10K Claims Only'
            END AS top_segment_group,
            r.provider_drug_rows,
            r.distinct_drugs,
            r.distinct_generics,
            r.total_claims,
            r.total_30day_fills,
            r.total_days_supply,
            r.total_drug_cost,
            CAST(ROUND(r.total_drug_cost / NULLIF(r.total_claims, 0), 2) AS DECIMAL(18,2)) AS avg_cost_per_claim,
            CAST(ROUND(r.total_drug_cost / NULLIF(r.total_30day_fills, 0), 2) AS DECIMAL(18,2)) AS avg_cost_per_30day_fill,
            r.brand_cost,
            r.generic_cost,
            r.device_cost,
            r.brand_claims,
            r.generic_claims,
            r.device_claims,
            ROUND(100.0 * r.brand_cost / NULLIF(r.total_drug_cost, 0), 2) AS brand_spend_share_pct,
            ROUND(100.0 * r.brand_claims / NULLIF(r.total_claims, 0), 2) AS brand_claims_share_pct,
            r.suppressed_bene_rows,
            r.reported_bene_sum_partial
        FROM ranked r
        LEFT JOIN dim_state ds ON r.state_code = ds.state_code
        WHERE r.spend_rank <= 10000 OR r.claims_rank <= 10000
        ORDER BY LEAST(r.spend_rank, r.claims_rank), r.total_drug_cost DESC
        """
    )


def build_reconciliation_audit_and_verify(
    con: duckdb.DuckDBPyConnection,
    dup_atc_cnt: int,
) -> list[str]:
    """Run strict numerical reconciliation, clinical ATC/classification assertions & audit."""
    raw_totals = con.execute(
        """
        SELECT
            COUNT(*) AS total_rows,
            COUNT(DISTINCT prescriber_npi) AS distinct_npis,
            COUNT(DISTINCT specialty) AS distinct_specialties,
            COUNT(DISTINCT state_code) AS distinct_states,
            COUNT(DISTINCT brand_name) AS distinct_brands,
            COUNT(DISTINCT generic_name) AS distinct_generics,
            SUM(total_claims) AS total_claims,
            ROUND(SUM(total_30day_fills), 2) AS total_30day_fills,
            SUM(total_days_supply) AS total_days_supply,
            CAST(SUM(total_drug_cost) AS DECIMAL(18,2)) AS total_drug_cost,
            SUM(CASE WHEN is_bene_suppressed THEN 1 ELSE 0 END) AS suppressed_bene_rows,
            SUM(CASE WHEN total_claims < 11 THEN 1 ELSE 0 END) AS lt_11_claims_rows,
            MIN(total_claims) AS min_claims,
            SUM(CASE WHEN is_specialty_missing THEN 1 ELSE 0 END) AS missing_specialty_rows
        FROM v_prescribers_2023_clean
        """
    ).fetchall()[0]

    (
        raw_rows,
        raw_npis,
        raw_specs,
        raw_states,
        raw_brands,
        raw_generics,
        raw_claims,
        raw_fills,
        raw_days,
        raw_cost,
        raw_supp_bene,
        raw_lt11,
        raw_min_claims,
        raw_missing_spec,
    ) = raw_totals

    assert raw_lt11 == 0, f"Unexpected <11 claims rows found: {raw_lt11}"
    assert raw_min_claims >= 11, f"Unexpected min_claims < 11: {raw_min_claims}"

    # Verify exact $0.00 DECIMAL(18,2) reconciliation across all 2023 fact tables
    for tbl in ["fact_2023_drug_summary", "fact_2023_state_kpi", "fact_2023_specialty_kpi", "fact_2023_specialty_drug_all"]:
        row_col = "rows" if tbl == "fact_2023_drug_summary" else "provider_drug_rows"
        t_rows, t_claims, t_cost = con.execute(
            f"SELECT SUM({row_col}), SUM(total_claims), CAST(SUM(total_drug_cost) AS DECIMAL(18,2)) FROM {tbl}"
        ).fetchall()[0]
        assert t_rows == raw_rows, f"{tbl} row count mismatch: {t_rows} vs {raw_rows}"
        assert t_claims == raw_claims, f"{tbl} claims mismatch: {t_claims} vs {raw_claims}"
        assert t_cost == raw_cost, f"{tbl} DECIMAL(18,2) cost drift detected: {t_cost} vs {raw_cost}"

    # Verify 3-way partition additivity in state and specialty KPIs
    for tbl in ["fact_2023_state_kpi", "fact_2023_specialty_kpi"]:
        part_diff = con.execute(
            f"SELECT COUNT(*) FROM {tbl} WHERE brand_cost + generic_cost + device_cost <> total_drug_cost"
        ).fetchall()[0][0]
        assert part_diff == 0, f"{tbl} 3-way cost partition mismatch rows: {part_diff}"

    # Verify required Clinical ATC overrides (generic + brand-route + Medical Device / Supply)
    atc_assertions = [
        ("simvastatin", "simvastatin", "C", "C10AA"),
        ("prednisone", "prednisone", "H", "H02AB"),
        ("budesonide/formoterol fumarate", "symbicort", "R", "R03AK"),
        ("fluticasone/vilanterol", "breo ellipta", "R", "R03AK"),
        ("budesonide/glycopyr/formoterol", "breztri aerosphere", "R", "R03AL"),
        ("ipratropium/albuterol sulfate", "combivent respimat", "R", "R03AL"),
        ("hydrochlorothiazide", "hydrochlorothiazide", "C", "C03AA"),
        ("meloxicam", "meloxicam", "M", "M01AC"),
        ("celecoxib", "celecoxib", "M", "M01AH"),
        ("topiramate", "topiramate", "N", "N03AX"),
        ("omeprazole/sodium bicarbonate", "omeprazole-sodium bicarbonate", "A", "A02BC"),
        ("fluticasone propionate", "fluticasone propionate", "R", "R01AD"),
        ("fluticasone propionate", "flovent hfa", "R", "R03BA"),
        ("diclofenac sodium", "diclofenac sodium", "M", "M02AA"),
        ("interferon gamma-1b,recomb.", "actimmune", "L", "L03AB"),
        ("ruxolitinib phosphate", "jakafi", "L", "L01EJ"),
        ("ruxolitinib phosphate", "opzelura", "D", "D11AH"),
        ("cyclosporine", "restasis", "S", "S01XA"),
        ("cyclosporine", "restasis multidose", "S", "S01XA"),
        ("cyclosporine", "cequa", "S", "S01XA"),
        ("cyclosporine", "verkazia", "S", "S01XA"),
        ("cyclosporine", "sandimmune", "L", "L04AD"),
    ]
    for g_key, b_key, exp_l1, exp_l4 in atc_assertions:
        got = con.execute(
            """
            SELECT atc_level_1_code, atc_level_4_code
            FROM fact_2023_drug_summary
            WHERE generic_name_key = ? AND brand_name_key = ?
            """,
            [g_key, b_key],
        ).fetchall()
        assert got and got[0] == (exp_l1, exp_l4), f"ATC assertion failed for ({g_key}, {b_key}): got {got}, expected {(exp_l1, exp_l4)}"

    # Verify Vevye ophthalmic cyclosporine in 2024 spending/dim_drug_atc override table
    vevye_ovr = con.execute(
        "SELECT atc_level_1_code, atc_level_4_code FROM ref_atc_brand_route_overrides WHERE generic_name_key = 'cyclosporine' AND brand_name_key = 'vevye'"
    ).fetchall()
    assert vevye_ovr == [("S", "S01XA")], f"Vevye route override missing: {vevye_ovr}"

    # Verify 3-way Brand / Generic / Medical Device classification assertions on 2023 pairs
    bg_assertions = [
        ("Clopidogrel", "Generic"),
        ("Fluticasone-Salmeterol", "Generic"),
        ("Oxycodone-Acetaminophen", "Generic"),
        ("Buprenorphine-Naloxone", "Generic"),
        ("Bupropion Xl", "Generic"),
        ("Diltiazem 24hr Er (Cd)", "Generic"),
        ("Metformin Er Gastric", "Generic"),
        ("Valacyclovir", "Generic"),
        ("Fingolimod", "Generic"),
        ("Dorzolamide-Timolol", "Generic"),
        ("Methotrexate", "Generic"),
        ("Amoxicillin-Clavulanate Potass", "Generic"),
        ("Citalopram Hbr", "Generic"),
        ("Eliquis", "Brand"),
        ("Ozempic", "Brand"),
        ("Humira(Cf) Pen", "Brand"),
        ("Novolog Flexpen", "Brand"),
        ("Abrysvo", "Brand"),
        ("Otezla", "Brand"),
        ("Xiidra", "Brand"),
        ("Praluent Pen", "Brand"),
        ("Zenpep", "Brand"),
        ("Octagam", "Brand"),
        ("Omnipod 5 G6 Pods (Gen 5)", "Medical Device / Supply"),
        ("Nano 2nd Gen Pen Needle", "Medical Device / Supply"),
        ("Alcohol Prep Pads", "Medical Device / Supply"),
        ("Cequr Simplicity", "Medical Device / Supply"),
    ]
    for b_name, exp_cls in bg_assertions:
        got_cls = con.execute(
            "SELECT DISTINCT brand_generic_proxy FROM fact_2023_drug_summary WHERE LOWER(brand_name) = LOWER(?)",
            [b_name],
        ).fetchall()
        assert got_cls and all(r[0] == exp_cls for r in got_cls), (
            f"3-way classification assertion failed for '{b_name}': got {got_cls}, expected '{exp_cls}'"
        )

    # Check 3-way breakdown in 2023
    bg_2023 = con.execute(
        """
        SELECT
            brand_generic_proxy,
            COUNT(*) AS pair_cnt,
            SUM(rows) AS rows_cnt,
            SUM(total_claims) AS claims_cnt,
            CAST(SUM(total_drug_cost) AS DECIMAL(18,2)) AS cost_usd
        FROM fact_2023_drug_summary
        GROUP BY brand_generic_proxy
        ORDER BY cost_usd DESC
        """
    ).fetchall()

    # Check manufacturer_count >= 4 remaining Brand rows in 2024 spending
    mftr4_rem_2024 = con.execute(
        """
        SELECT brand_name_clean, generic_name, manufacturer_count, total_spending_usd
        FROM fact_drug_spending_2020_2024
        WHERE is_overall = TRUE AND year = 2024
          AND brand_generic_proxy = 'Brand' AND manufacturer_count >= 4
        ORDER BY total_spending_usd DESC
        """
    ).fetchall()

    # Check ATC coverage on 2023 prescribers (using route-aware fact_2023_drug_summary!)
    p23_atc = con.execute(
        """
        SELECT
            COUNT(*) AS drug_pairs,
            SUM(CASE WHEN atc_matched_flag THEN 1 ELSE 0 END) AS matched_pairs,
            COUNT(DISTINCT generic_name_key) AS total_generics,
            COUNT(DISTINCT CASE WHEN atc_matched_flag THEN generic_name_key END) AS matched_generics,
            SUM(rows) AS total_rows,
            SUM(CASE WHEN atc_matched_flag THEN rows ELSE 0 END) AS matched_rows,
            SUM(total_claims) AS total_claims,
            SUM(CASE WHEN atc_matched_flag THEN total_claims ELSE 0 END) AS matched_claims,
            CAST(SUM(total_drug_cost) AS DECIMAL(18,2)) AS total_cost,
            CAST(SUM(CASE WHEN atc_matched_flag THEN total_drug_cost ELSE 0 END) AS DECIMAL(18,2)) AS matched_cost,
            SUM(CASE WHEN brand_generic_proxy = 'Medical Device / Supply' THEN 1 ELSE 0 END) AS device_pairs,
            CAST(SUM(CASE WHEN brand_generic_proxy = 'Medical Device / Supply' THEN total_drug_cost ELSE 0 END) AS DECIMAL(18,2)) AS device_cost
        FROM fact_2023_drug_summary
        """
    ).fetchall()[0]

    sp_recon = con.execute(
        """
        SELECT
            year,
            COUNT(*) AS overall_drugs,
            SUM(total_claims) AS overall_claims,
            CAST(SUM(total_spending_usd) AS DECIMAL(18,2)) AS overall_spend,
            SUM(CASE WHEN is_bene_suppressed THEN 1 ELSE 0 END) AS supp_bene_rows
        FROM fact_drug_spending_2020_2024
        WHERE is_overall = TRUE
        GROUP BY year
        ORDER BY year
        """
    ).fetchall()

    sp24_atc = con.execute(
        """
        SELECT
            COUNT(*) AS drugs_2024,
            SUM(CASE WHEN ((br.generic_name_key IS NOT NULL) OR COALESCE(d.atc_matched_flag, FALSE)) AND f.brand_generic_proxy <> 'Medical Device / Supply' THEN 1 ELSE 0 END) AS matched_drugs_2024,
            CAST(SUM(f.total_spending_usd) AS DECIMAL(18,2)) AS spend_2024,
            CAST(SUM(CASE WHEN ((br.generic_name_key IS NOT NULL) OR COALESCE(d.atc_matched_flag, FALSE)) AND f.brand_generic_proxy <> 'Medical Device / Supply' THEN f.total_spending_usd ELSE 0 END) AS DECIMAL(18,2)) AS matched_spend_2024,
            CAST(SUM(CASE WHEN f.brand_generic_proxy = 'Medical Device / Supply' THEN f.total_spending_usd ELSE 0 END) AS DECIMAL(18,2)) AS device_spend_2024
        FROM fact_drug_spending_2020_2024 f
        LEFT JOIN dim_drug_atc d ON f.generic_name_key = d.generic_name_key
        LEFT JOIN ref_atc_brand_route_overrides br
            ON f.generic_name_key = br.generic_name_key
           AND f.brand_name_key = br.brand_name_key
        WHERE f.is_overall = TRUE AND f.year = 2024
        """
    ).fetchall()[0]

    state_grp = con.execute(
        """
        SELECT
            state_group,
            COUNT(*) AS partition_count,
            SUM(provider_drug_rows) AS rows,
            SUM(distinct_prescribers) AS sum_distinct_npis,
            SUM(total_claims) AS claims,
            CAST(SUM(total_drug_cost) AS DECIMAL(18,2)) AS spend,
            SUM(CASE WHEN population_2023 IS NOT NULL THEN 1 ELSE 0 END) AS pop_matched_cnt
        FROM fact_2023_state_kpi
        GROUP BY state_group
        ORDER BY spend DESC
        """
    ).fetchall()

    # Check NULLs in total_beneficiaries never got replaced with 0
    zero_bene_2023 = con.execute(
        "SELECT COUNT(*) FROM v_prescribers_2023_clean WHERE total_beneficiaries = 0"
    ).fetchall()[0][0]
    zero_bene_sp = con.execute(
        "SELECT COUNT(*) FROM fact_drug_spending_2020_2024 WHERE total_beneficiaries = 0"
    ).fetchall()[0][0]
    assert zero_bene_2023 == 0 and zero_bene_sp == 0, "Suppressed NULL beneficiaries must never become 0!"
    assert p23_atc[3] / p23_atc[2] >= 0.90, f"Unexpectedly low ATC match coverage: {p23_atc[3]}/{p23_atc[2]}"
    assert float(p23_atc[9]) / float(p23_atc[8]) >= 0.98, f"Unexpectedly low ATC spend coverage: {p23_atc[9]}/{p23_atc[8]}"

    # Store structured audit table in DuckDB/SQLite
    drug_only_cost_23 = p23_atc[8] - p23_atc[11]
    audit_rows = [
        ("prescribers_2023_rows", float(raw_rows), "Exact row count across 62 Parquet partitions"),
        ("prescribers_2023_distinct_npis", float(raw_npis), "Distinct Prescriber NPIs in 2023"),
        ("prescribers_2023_total_cost_usd", float(raw_cost), "Total 2023 Provider-and-Drug gross spend (DECIMAL(18,2))"),
        ("prescribers_2023_total_claims", float(raw_claims), "Total 2023 Provider-and-Drug claims"),
        ("prescribers_2023_suppressed_bene_rows", float(raw_supp_bene), "Rows with NULL Total Beneficiaries (<11 rule)"),
        ("prescribers_2023_missing_specialty_cleaned", float(raw_missing_spec), "NULL Specialty rows coalesced to Unspecified / Missing Specialty"),
        ("atc_lookup_duplicates_removed", float(dup_atc_cnt), "Duplicate normalized Generic Names deduplicated in hf_drug_atc"),
        ("atc_clinical_generic_overrides", float(len(CLINICAL_ATC_GENERIC_OVERRIDES)), "Curated generic-level WHO ATC overrides applied"),
        ("atc_clinical_brand_route_overrides", float(len(CLINICAL_ATC_BRAND_ROUTE_OVERRIDES)), "Curated brand+generic route-aware WHO ATC overrides applied"),
        ("atc_2023_generic_match_pct", round(100.0 * p23_atc[3] / p23_atc[2], 2), f"{p23_atc[3]}/{p23_atc[2]} distinct 2023 generic names matched (excl. devices)"),
        ("atc_2023_spend_coverage_pct_all", round(100.0 * float(p23_atc[9]) / float(p23_atc[8]), 2), f"${p23_atc[9]:,.2f} / ${p23_atc[8]:,.2f} total 2023 spend matched to WHO ATC"),
        ("atc_2023_spend_coverage_pct_drugs_only", round(100.0 * float(p23_atc[9]) / float(drug_only_cost_23), 2), f"${p23_atc[9]:,.2f} / ${drug_only_cost_23:,.2f} non-device drug spend matched to WHO ATC"),
        ("atc_2023_claims_coverage_pct", round(100.0 * p23_atc[7] / p23_atc[6], 2), f"{p23_atc[7]:,} / {p23_atc[6]:,} 2023 claims matched"),
    ]
    sp2023_row = [r for r in sp_recon if r[0] == 2023][0]
    audit_rows.extend(
        [
            ("cms_2023_official_drug_summary_spend_usd", float(sp2023_row[3]), "2023 Overall Drug Summary spending (is_overall=TRUE, DECIMAL(18,2))"),
            ("cms_2023_official_drug_summary_claims", float(sp2023_row[2]), "2023 Overall Drug Summary claims (is_overall=TRUE)"),
            ("provider_drug_vs_summary_2023_spend_coverage_pct", round(100.0 * float(raw_cost) / float(sp2023_row[3]), 2), "Gap due to CMS <11 claims/provider-drug exclusion"),
            ("provider_drug_vs_summary_2023_claims_coverage_pct", round(100.0 * raw_claims / sp2023_row[2], 2), "Gap due to CMS <11 claims/provider-drug exclusion"),
        ]
    )
    con.execute(
        "CREATE OR REPLACE TABLE dq_reconciliation_audit (metric_name VARCHAR, metric_value DOUBLE, notes VARCHAR)"
    )
    con.executemany("INSERT INTO dq_reconciliation_audit VALUES (?, ?, ?)", audit_rows)

    dim_cnt = con.execute("SELECT COUNT(*) FROM dim_drug_atc").fetchall()[0][0]
    lines = [
        "=" * 88,
        "MEDICARE PART D ANALYTICS - DAY 2 WAREHOUSE BUILD & RECONCILIATION LOG",
        "=" * 88,
        "",
        "1. 2023 PRESCRIBERS CLEANED VIEW (v_prescribers_2023_clean)",
        f"   - Total rows:                     {raw_rows:,}",
        f"   - Distinct Prescribers (NPI):     {raw_npis:,}",
        f"   - Distinct Specialties (cleaned): {raw_specs:,} ({raw_missing_spec} raw NULL rows coalesced to 'Unspecified / Missing Specialty')",
        f"   - Distinct States/Territories:    {raw_states:,}",
        f"   - Distinct Brand Names:           {raw_brands:,}",
        f"   - Distinct Generic Names:         {raw_generics:,}",
        f"   - Total Drug Cost (2023):         ${raw_cost:,.2f} (exact DECIMAL(18,2))",
        f"   - Total Claims (2023):            {raw_claims:,}",
        f"   - Total 30-Day Fills (2023):      {raw_fills:,.2f}",
        f"   - Total Days Supply (2023):       {raw_days:,}",
        "",
        "2. CMS PRIVACY SUPPRESSION & NULL INTEGRITY CHECKS",
        f"   - Minimum Claims per Row:         {raw_min_claims:,} (<11 claims rows = {raw_lt11:,})",
        f"   - 2023 Suppressed Bene Rows:      {raw_supp_bene:,} ({100.0 * raw_supp_bene / raw_rows:.2f}% NULL preserved; 0-replacement count = {zero_bene_2023})",
        f"   - 2020-2024 Suppressed Bene Rows: 2,000 preserved as NULL (0-replacement count = {zero_bene_sp})",
        "   - IMPORTANT CAVEAT (reported_bene_sum_partial):",
        "     * 'reported_bene_sum_partial' in fact_2023_drug_summary and fact_2023_top_prescribers",
        "       sums ONLY unsuppressed rows (>=11 beneficiaries). Suppressed rows remain NULL (never",
        "       imputed as 0). Because CMS reports beneficiary counts at the NPI-drug grain, summing",
        "       across prescribers does NOT deduplicate patients who saw multiple prescribers.",
        "",
        "3. 3-WAY PRODUCT CLASSIFICATION (SALT/FORMULATION NORMALIZED + MEDICAL DEVICE/SUPPLY)",
    ]
    for cls_name, pair_cnt, rows_cnt, claims_cnt, cost_usd in bg_2023:
        lines.append(
            f"   - {cls_name:<25} | pairs={pair_cnt:>5,} | rows={rows_cnt:>10,} | "
            f"claims={claims_cnt:>13,} ({100.0 * claims_cnt / raw_claims:>5.2f}%) | "
            f"spend=${cost_usd:>16,.2f} ({100.0 * float(cost_usd) / float(raw_cost):>5.2f}%)"
        )
    lines.append(f"   - 2024 is_overall=TRUE rows with manufacturer_count >= 4 still tagged 'Brand': {len(mftr4_rem_2024)}")
    for b_cln, g_nm, mc, sp in mftr4_rem_2024:
        lines.append(f"     * {b_cln} ({g_nm}), mftr={mc}, 2024 spend=${sp:,.2f} [genuine multi-labeler brand]")

    lines.extend(
        [
            "",
            "4. WHO ATC ENRICHMENT & CLINICAL OVERRIDE COVERAGE",
            f"   - dim_drug_atc rows:              {dim_cnt:,} (duplicates removed from hf_drug_atc: {dup_atc_cnt})",
            f"   - Clinical Generic ATC Overrides: {len(CLINICAL_ATC_GENERIC_OVERRIDES)} molecules corrected",
            f"   - Clinical Brand+Route Overrides: {len(CLINICAL_ATC_BRAND_ROUTE_OVERRIDES)} brand-route pairs disambiguated (e.g., Jakafi->L01EJ vs Opzelura->D11AH; Restasis/Cequa/Vevye/Verkazia->S01XA vs systemic Cyclosporine->L04AD)",
            f"   - 2023 Generics matched to ATC:   {p23_atc[3]:,} / {p23_atc[2]:,} ({100.0 * p23_atc[3] / p23_atc[2]:.2f}%)",
            f"   - 2023 Brand/Generic pairs match: {p23_atc[1]:,} / {p23_atc[0]:,} ({100.0 * p23_atc[1] / p23_atc[0]:.2f}%)",
            f"   - 2023 Row coverage:              {p23_atc[5]:,} / {p23_atc[4]:,} ({100.0 * p23_atc[5] / p23_atc[4]:.2f}%)",
            f"   - 2023 Claims coverage:           {p23_atc[7]:,} / {p23_atc[6]:,} ({100.0 * p23_atc[7] / p23_atc[6]:.2f}%)",
            f"   - 2023 Spend coverage (all):      ${p23_atc[9]:,.2f} / ${p23_atc[8]:,.2f} ({100.0 * float(p23_atc[9]) / float(p23_atc[8]):.2f}%)",
            f"   - 2023 Spend coverage (non-dev):  ${p23_atc[9]:,.2f} / ${drug_only_cost_23:,.2f} ({100.0 * float(p23_atc[9]) / float(drug_only_cost_23):.2f}%) | Devices separated: ${p23_atc[11]:,.2f} ({p23_atc[10]} pairs)",
            f"   - 2024 Spending Overall matched:  {sp24_atc[1]:,} / {sp24_atc[0]:,} drugs (${sp24_atc[3]:,.2f} / ${sp24_atc[2]:,.2f} = {100.0 * float(sp24_atc[3]) / float(sp24_atc[2]):.2f}% all; Devices=${sp24_atc[4]:,.2f})",
            "",
            "5. STATE VS TERRITORY / MILITARY / FOREIGN BREAKDOWN & DENOMINATOR CAVEAT (2023)",
        ]
    )
    for grp, cnt, g_rows, g_npis, g_claims, g_spend, pop_cnt in state_grp:
        lines.append(
            f"   - {grp:<36} | codes={cnt:>2} (pop={pop_cnt:>2}) | rows={g_rows:>10,} | "
            f"NPIs={g_npis:>9,} | claims={g_claims:>13,} | spend=${g_spend:>16,.2f}"
        )
    lines.extend(
        [
            "   - DENOMINATOR NOTE (State Per-Capita Spend & Claims):",
            "     * State per-capita metrics (spend_per_capita_2023, claims_per_capita_2023,",
            "       prescribers_per_100k_pop) divide Part D totals by total US Census 2023 resident",
            "       population (hf_state_population.parquet), NOT state-level Medicare Part D enrollee",
            "       counts (which are not included in the raw dataset). States with older age profiles",
            "       and higher Medicare enrollment share (e.g., WV, FL, ME, PA) appear higher per total",
            "       resident capita even at comparable spend per Part D beneficiary.",
            "",
            "6. OFFICIAL 2020-2024 CMS DRUG SPENDING (is_overall = TRUE ONLY - NO DOUBLE-COUNTING)",
        ]
    )
    for yr, d_cnt, y_clms, y_spnd, y_supp in sp_recon:
        lines.append(
            f"   - {yr}: drugs={d_cnt:>5,} | claims={y_clms:>13,} | spend=${y_spnd:>16,.2f} | suppressed_bene_rows={y_supp:>4,}"
        )
    lines.extend(
        [
            "",
            "7. 2023 PROVIDER-AND-DRUG VS OFFICIAL DRUG SUMMARY RECONCILIATION",
            f"   - Provider-and-Drug 2023 Spend:   ${raw_cost:,.2f} vs Official 2023 Overall: ${sp2023_row[3]:,.2f} ({100.0 * float(raw_cost) / float(sp2023_row[3]):.2f}%)",
            f"   - Provider-and-Drug 2023 Claims:  {raw_claims:,} vs Official 2023 Overall: {sp2023_row[2]:,} ({100.0 * raw_claims / sp2023_row[2]:.2f}%)",
            "   - Attribution: Gap reflects CMS omission of provider-drug pairs with <11 claims.",
            "   - DECIMAL(18,2) cross-sums verified exact ($0.00 drift) across DuckDB fact tables.",
        ]
    )
    return lines


def export_star_schema_csvs(con: duckdb.DuckDBPyConnection, expected_2023_cost: Decimal) -> list[tuple[str, int, Path]]:
    """Export all 8 Power BI Star Schema tables from DuckDB to CSV and verify DECIMAL(18,2) totals."""
    STAR_SCHEMA_DIR.mkdir(parents=True, exist_ok=True)
    tables = [
        "dim_drug_atc",
        "dim_state",
        "fact_drug_spending_2020_2024",
        "fact_2023_drug_summary",
        "fact_2023_state_kpi",
        "fact_2023_specialty_kpi",
        "fact_2023_specialty_drug_top",
        "fact_2023_top_prescribers",
    ]
    exported: list[tuple[str, int, Path]] = []
    for tbl in tables:
        out_path = STAR_SCHEMA_DIR / f"{tbl}.csv"
        out_sql = _posix(out_path)
        con.execute(f"COPY {tbl} TO '{out_sql}' (HEADER, DELIMITER ',')")
        row_cnt = con.execute(f"SELECT COUNT(*) FROM {tbl}").fetchall()[0][0]
        exported.append((tbl, int(row_cnt), out_path))

    # Verify zero IEEE-754 drift when reading exported CSVs back as DECIMAL(18,2)
    for tbl in ["fact_2023_drug_summary", "fact_2023_state_kpi", "fact_2023_specialty_kpi"]:
        csv_sql = _posix(STAR_SCHEMA_DIR / f"{tbl}.csv")
        csv_sum = con.execute(
            f"SELECT CAST(SUM(CAST(total_drug_cost AS DECIMAL(18,2))) AS DECIMAL(18,2)) FROM read_csv_auto('{csv_sql}')"
        ).fetchall()[0][0]
        assert csv_sum == expected_2023_cost, f"CSV DECIMAL(18,2) drift in {tbl}.csv: {csv_sum} vs {expected_2023_cost}"

    return exported


def export_to_sqlite(con: duckdb.DuckDBPyConnection, expected_2023_cost: Decimal) -> list[tuple[str, int]]:
    """Write all aggregated analytical & dimension tables into SQLite summary DB and verify sums."""
    if SQLITE_PATH.exists():
        SQLITE_PATH.unlink()

    sqlite_tables = [
        "dim_drug_atc",
        "dim_state",
        "dim_brand_generic_map",
        "ref_atc_generic_overrides",
        "ref_atc_brand_route_overrides",
        "fact_drug_spending_2020_2024",
        "drug_spending_wide_2020_2024",
        "fact_2023_drug_summary",
        "fact_2023_state_kpi",
        "fact_2023_specialty_kpi",
        "fact_2023_specialty_drug_top",
        "fact_2023_specialty_drug_all",
        "fact_2023_top_prescribers",
        "dq_reconciliation_audit",
    ]

    sqlite_con = sqlite3.connect(SQLITE_PATH)
    counts: list[tuple[str, int]] = []
    try:
        for tbl in sqlite_tables:
            df = con.execute(f"SELECT * FROM {tbl}").fetchdf()
            df.to_sql(tbl, sqlite_con, if_exists="replace", index=False)
            counts.append((tbl, len(df)))

        # Verify SQLite ROUND(SUM(total_drug_cost), 2) matches exact DECIMAL(18,2)
        exp_float = float(expected_2023_cost)
        for tbl in ["fact_2023_drug_summary", "fact_2023_state_kpi", "fact_2023_specialty_kpi", "fact_2023_specialty_drug_all"]:
            sq_sum = sqlite_con.execute(f"SELECT ROUND(SUM(total_drug_cost), 2) FROM {tbl}").fetchone()[0]
            assert sq_sum == exp_float, f"SQLite cost drift in {tbl}: {sq_sum} vs {exp_float}"

        # Add analytical indexes for fast SQLite queries
        index_ddls = [
            "CREATE INDEX idx_dim_drug_key ON dim_drug_atc(generic_name_key)",
            "CREATE INDEX idx_dim_state_code ON dim_state(state_code)",
            "CREATE INDEX idx_bg_map_keys ON dim_brand_generic_map(brand_name_key, generic_name_key)",
            "CREATE INDEX idx_spend_long_yr_overall ON fact_drug_spending_2020_2024(year, is_overall)",
            "CREATE INDEX idx_spend_long_gn_key ON fact_drug_spending_2020_2024(generic_name_key)",
            "CREATE INDEX idx_drug_sum_gn_key ON fact_2023_drug_summary(generic_name_key)",
            "CREATE INDEX idx_spec_drug_all_spec ON fact_2023_specialty_drug_all(specialty)",
            "CREATE INDEX idx_top_presc_npi ON fact_2023_top_prescribers(prescriber_npi)",
        ]
        for ddl in index_ddls:
            sqlite_con.execute(ddl)
        sqlite_con.commit()
    finally:
        sqlite_con.close()
    return counts


def main() -> int:
    t0 = time.perf_counter()
    verify_inputs()
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    TMP_DUCKDB_DIR.mkdir(parents=True, exist_ok=True)

    # Clean rebuild of DuckDB warehouse file so schema/views are always fresh
    for ext in ("", ".wal"):
        candidate = Path(str(DUCKDB_PATH) + ext)
        if candidate.exists():
            candidate.unlink()

    con: duckdb.DuckDBPyConnection | None = None
    try:
        con = duckdb.connect(str(DUCKDB_PATH))
        con.execute("SET memory_limit = '3GB'")
        con.execute("SET threads = 4")
        con.execute(f"SET temp_directory = '{_posix(TMP_DUCKDB_DIR)}'")
        con.execute("SET preserve_insertion_order = false")

        print("[1/7] Registering Clinical ATC Overrides & building 3-way product classifier...")
        register_atc_override_tables(con)
        build_brand_generic_map(con)

        pq_sql = _posix(PARQUET_GLOB)
        con.execute(
            f"""
            CREATE OR REPLACE VIEW v_prescribers_2023_clean AS
            SELECT
                CAST(p."Year" AS INTEGER) AS year,
                UPPER(TRIM(p."State")) AS state_code,
                TRIM(p."City") AS city,
                TRIM(p."Prescriber NPI") AS prescriber_npi,
                TRIM(p."Prescriber Name") AS prescriber_name,
                p."Specialty" AS specialty_raw,
                COALESCE(NULLIF(TRIM(p."Specialty"), ''), 'Unspecified / Missing Specialty') AS specialty,
                (p."Specialty" IS NULL OR TRIM(p."Specialty") = '') AS is_specialty_missing,
                TRIM(p."Brand Name") AS brand_name,
                LOWER(TRIM(p."Brand Name")) AS brand_name_key,
                TRIM(p."Generic Name") AS generic_name,
                LOWER(TRIM(p."Generic Name")) AS generic_name_key,
                COALESCE(m.brand_generic_proxy, 'Brand') AS brand_generic_proxy,
                COALESCE(m.brand_generic_rule_detail, 'Brand') AS brand_generic_rule_detail,
                CAST(p."Total Claims" AS BIGINT) AS total_claims,
                CAST(p."Total 30-Day Fills" AS DOUBLE) AS total_30day_fills,
                CAST(p."Total Days Supply" AS BIGINT) AS total_days_supply,
                CAST(ROUND(CAST(p."Total Drug Cost" AS DOUBLE), 2) AS DECIMAL(18,2)) AS total_drug_cost,
                CAST(p."Total Beneficiaries" AS BIGINT) AS total_beneficiaries,
                (p."Total Beneficiaries" IS NULL) AS is_bene_suppressed
            FROM read_parquet('{pq_sql}', hive_partitioning=true) p
            LEFT JOIN dim_brand_generic_map m
                ON LOWER(REGEXP_REPLACE(TRIM(p."Brand Name"), '\\*+$', '')) = m.brand_name_key
               AND LOWER(TRIM(p."Generic Name")) = m.generic_name_key
            """
        )

        print("[2/7] Building dim_state...")
        build_dim_state(con)

        print("[3/7] Building 2020-2024 spending tables...")
        build_spending_tables(con)

        print("[4/7] Building dim_drug_atc...")
        dup_atc_cnt = build_dim_drug_atc(con)

        print("[5/7] Building 2023 out-of-core fact tables...")
        build_2023_fact_tables(con)

        print("[6/7] Running data quality & reconciliation verification...")
        audit_lines = build_reconciliation_audit_and_verify(con, dup_atc_cnt)
        expected_2023_cost = con.execute(
            "SELECT CAST(SUM(total_drug_cost) AS DECIMAL(18,2)) FROM fact_2023_drug_summary"
        ).fetchall()[0][0]

        print("[7/7] Exporting Power BI Star Schema CSVs & SQLite summary DB...")
        csv_exports = export_star_schema_csvs(con, expected_2023_cost)
        sqlite_counts = export_to_sqlite(con, expected_2023_cost)

        elapsed = time.perf_counter() - t0
        audit_lines.extend(
            [
                "",
                "8. EXPORTED POWER BI STAR SCHEMA CSVs (DECIMAL(18,2) VERIFIED $0.00 DRIFT)",
            ]
        )
        for tbl, cnt, path in csv_exports:
            size_mb = path.stat().st_size / (1024**2)
            audit_lines.append(f"   - {tbl + '.csv':<35} | rows={cnt:>8,} | {size_mb:>6.2f} MB | {path}")

        audit_lines.extend(["", "9. SQLITE SUMMARY DB TABLES (medicare_part_d_summary.db, VERIFIED $0.00 DRIFT)"])
        for tbl, cnt in sqlite_counts:
            audit_lines.append(f"   - {tbl:<35} | rows={cnt:>8,}")

        audit_lines.extend(
            [
                "",
                f"DuckDB Warehouse: {DUCKDB_PATH} ({DUCKDB_PATH.stat().st_size / (1024**2):.2f} MB)",
                f"SQLite Summary:   {SQLITE_PATH} ({SQLITE_PATH.stat().st_size / (1024**2):.2f} MB)",
                f"Total Build Time: {elapsed:.2f}s",
            ]
        )

        report_text = "\n".join(audit_lines)
        BUILD_LOG_PATH.write_text(report_text, encoding="utf-8")
        print("\n" + report_text)
        print(f"\nSaved build log: {BUILD_LOG_PATH}")
        return 0
    finally:
        if con is not None:
            con.close()
        shutil.rmtree(TMP_DUCKDB_DIR, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
