Place the official CMS Medicare Part D dataset file (CSV or ZIP) plus the
Data Dictionary and Methodology PDF inside this folder:

  d:\Healthcare data analyst projects\Project 1\medicare-part-d-analytics\data\raw\

Official CMS landing page (all Part D Prescriber datasets):
  https://data.cms.gov/provider-summary-by-type-of-service/medicare-part-d-prescribers

Recommended file (supports both Project 1 & Project 3):
  - "Medicare Part D Prescribers - by Provider and Drug" (latest year, e.g. 2023/2024)
  - Also download the Data Dictionary & Methodology PDF from the same page.

Note: Do NOT open the full Provider-and-Drug CSV in Excel (it has tens of
millions of rows and multiple GBs). Once placed here, run:
  python scripts/01_inspect_raw_data.py
The script automatically uses RAM-safe chunked reading and generates a
1,000-row sample Excel preview in data/processed/sample_1000_rows.xlsx.
