# Provenance

All files retrieved on 2026-11-29 (UTC) by `scripts/fetch.mjs` with the User-Agent `datahub-commons-refresh/1.0 (+https://github.com/datasets; hello@datahub.io)`. No API key. `sources.json` lists every file with its URL, bytes, SHA-256 and Last-Modified; the refresh job rewrites it.

Publisher: Centers for Medicare & Medicaid Services (CMS), Office of Enterprise Data and Analytics (OEDA). Dataset: Medicare Part D Spending by Drug, annual release, data year 2024 (temporal coverage in the catalog: 2024-01-01 to 2024-12-31; the CSV holds 2020-2024). Catalog modified date: 2026-06-25. Dataset series id on data.cms.gov: `7e0b4365-fd63-4a29-8f5e-e0ac9f66a81b`.

| File | What it is | Bytes | Upstream Last-Modified | SHA-256 |
|---|---|---|---|---|
| `medicare-part-d-spending-by-drug.csv` | The data: one row per brand name, generic name and manufacturer (including CMS's "Overall" row), five years of columns, from https://data.cms.gov/sites/default/files/2026-06/98218f98-166c-4723-8438-c344a4ef96a6/DSD_PTD_RY26_P04_V10_DY24_BGM.csv | 5,326,806 | Tue, 09 Jun 2026 15:14:23 GMT | `5dcc9d7bd7d7f88d9f6b24485c06d961ed6d70f9aa6deffa50dd47a6854c2a55` |
| `cms-dataset-resources.json` | data.cms.gov API listing of the release's files (CSV, dictionary, methodology, Excel reports) | 1,121 | | see `sources.json` |
| `cms-data-dictionary.json` | Column definitions from the data API | 10,217 | | see `sources.json` |
| `cms-data-dictionary.pdf` | CMS data dictionary, dated 06/03/2026 | 298,226 | Tue, 09 Jun 2026 | `d34b0147f259cde20e3d83e8d07c61320d1e4feb0acc17c36f6a63c28f4a0f6a` |
| `cms-methodology.pdf` | CMS methodology (gross cost, weighting, outlier flags, 11-claim rule) | 191,996 | Thu, 25 Jun 2026 | `1c85179d15c7012a66ecef55e03fec43397d88044fec35358cf11f81be3c2db3` |
| `cms-catalog-entry.json` | This dataset's entry in https://data.cms.gov/data.json (DCAT-US catalog), with the `license` of each distribution. Extracted once on 2026-11-29; not refreshed by `fetch.mjs` (the catalog is 18 MB) | | | |
| `usa-gov-government-copyright.html` | https://www.usa.gov/government-copyright, where the catalog's licence URL https://www.usa.gov/government-works redirects | 40,560 | | see `sources.json` |

Not used: the release's Excel reports (zip, 55 MB), which add CMS's consumer drug-use descriptions; those come from a commercial drug database, so they are left out.

## Terms of use and licence

Read before any data was fetched (29 November 2026).

- data.cms.gov has no terms-of-use page. Its footer links only to the CMS privacy policy (https://www.cms.gov/privacy/), the No Fear Act page and FOIA; https://data.cms.gov/terms-of-use serves the site's empty app shell. No restriction on automated download, redistribution or commercial use was found. The site publishes a keyless public data API with API docs (https://data.cms.gov/apidocs); robots.txt asks for a 10-second crawl delay and disallows only admin, search, login and the `download-request` and tracker endpoints, none of which this package uses. `fetch.mjs` makes six requests, 1.5 seconds apart, once a month.
- The DCAT-US catalog entry (`cms-catalog-entry.json`) gives `"accessLevel": "public"` and, for each distribution (API and CSV), `"license": "https://www.usa.gov/government-works"`.
- USA.gov, "Government works" (the page that URL redirects to, archived): "Government work is something created by a U.S. government officer or employee as part of their official duties." It adds that federal websites may include material protected by others, and that government materials cannot be used "in a way that implies endorsement by a government agency".
- The data are aggregate statistics compiled by CMS from Part D Prescription Drug Event records. The methodology says: "All direct identifiers have been removed from this data file."

Label: `US-PD` (public domain, US federal government work), as the catalog states. Drug and manufacturer names are factual identifiers. DataHub's package does not imply CMS endorsement. CMS asks for no specific citation; the README cites CMS.

## Definitions quoted from CMS

Methodology (`cms-methodology.pdf`):

> Drug spending metrics for Medicare Part D drugs are based on the gross drug cost, which includes ingredient cost, dispensing fees, sales tax, and applicable vaccine administration fees. Medicare Part D drug spending represents total spending for the prescription claim, including amounts paid by the Medicare Part D plan and beneficiary payments. The Medicare Part D spending metrics do not reflect any manufacturers' rebates or other price concessions as CMS is prohibited from publicly disclosing such information.

> All Part D organization and plan types are included, although over-the-counter drugs in the PDE data are excluded as well as drugs with fewer than 11 claims in the most recent year. [...] Since 5-year trend information is presented, any drug information in years prior to the most recent year with fewer than 11 claims have been redacted.

> Medicare Part D PDE records were summarized by drug by linking National Drug Codes (NDCs) available in the PDE data to a commercially available database and aggregated across all strengths, dosage forms, and routes of administration to the drug brand name and generic name.

Outlier flag (dictionary): "set to "1" when a drug's Average Spending per Dosage Unit is substantially impacted by outlier records in a given year". Brand name (dictionary): "' * ' indicates that the average spending per dosage unit reflects multiple routes of administration of the drug".

Beneficiary suppression is **not** described in the dictionary or methodology. It is inferred from the data: 2,000 drug-years have spending and claims (at least 11) but a blank beneficiary count, and the smallest published count is 11.

## How the CSV is made

`scripts/build.mjs` reshapes the wide CSV (one row per drug and manufacturer, columns per year) into one row per drug, manufacturer and year, keeping only years with reported spending, and copies values unchanged. Checks made when building (2026-11-29), any failure stops the build:

- Five consecutive years of columns (2020-2024); no duplicate brand/generic/manufacturer rows; every row has the header's field count.
- Every drug (3,625 brand/generic pairs) has exactly one Overall row; its `Tot_Mftr` equals its number of manufacturer rows.
- For each drug and year, manufacturer rows add up to the Overall row for spending, claims and dosage units (largest relative difference 5.6e-11, rounding), and no manufacturer row exceeds the Overall row; no manufacturer value where the Overall value is blank.
- Where spending is present, claims and units are present and claims are at least 11; published beneficiary counts are at least 11; outlier flags are 0, 1 or blank; every value is numeric.

Result: 61,405 rows (2020: 10,303; 2021: 11,198; 2022: 12,122; 2023: 13,246; 2024: 14,536).
