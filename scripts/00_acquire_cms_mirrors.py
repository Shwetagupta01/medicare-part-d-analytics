"""Day 1: Acquire Official CMS Medicare Part D Data via Unblocked Public Mirrors.

Why this script exists:
- Direct requests to data.cms.gov from Indian IP ranges currently hit an
  Akamai EdgeSuite HTTP 403 ("Access Denied") WAF block.
- To proceed legitimately without bypassing access controls, this script downloads:
  1. Official unmodified CMS "Medicare Part D Spending by Drug" (2020-2024) CSV,
     Data Dictionary PDF, Methodology PDF, and SHA-256 provenance from GitHub
     (datasets/medicare-part-d-drug-spending).
  2. CMS 2023 "Medicare Part D Prescribers - by Provider and Drug" state-partitioned
     Parquet files + WHO ATC therapeutic classification lookup from Hugging Face
     (mbateya/medicare_part_d_prescribers).

Why Parquet + DuckDB is safer for a 16 GB laptop:
- The uncompressed Provider-and-Drug CSV is ~1.5-3+ GB and can crash naive
  pandas.read_csv() on 6 GB free RAM.
- Partitioned Parquet stores the same 2023 US dataset in ~338 MB and allows
  DuckDB to query tens of millions of rows out-of-core without exhausting RAM.
"""

from concurrent.futures import ThreadPoolExecutor, as_completed
import json
from pathlib import Path
import sys
import urllib.parse
import urllib.request


PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"
PARQUET_2023_DIR = RAW_DIR / "prescribers_2023"

GITHUB_BASE = "https://raw.githubusercontent.com/datasets/medicare-part-d-drug-spending/main"
HF_TREE_URL = (
    "https://huggingface.co/api/datasets/mbateya/medicare_part_d_prescribers"
    "/tree/main/prescribers/year=2023?recursive=true"
)
HF_RAW_BASE = "https://huggingface.co/datasets/mbateya/medicare_part_d_prescribers/resolve/main"
USER_AGENT = "medicare-part-d-analytics-setup/1.0"


def download_file(url: str, dest: Path, expected_size: int | None = None) -> tuple[str, int]:
    """Download a file atomically, skipping if already present with matching size."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and expected_size is not None and dest.stat().st_size == expected_size:
        return dest.name, dest.stat().st_size

    tmp_path = dest.with_suffix(dest.suffix + ".tmp")
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=120) as resp, open(tmp_path, "wb") as out:
        while True:
            chunk = resp.read(1024 * 256)
            if not chunk:
                break
            out.write(chunk)

    actual_size = tmp_path.stat().st_size
    if expected_size is not None and actual_size != expected_size:
        tmp_path.unlink(missing_ok=True)
        raise IOError(f"Size mismatch for {dest.name}: expected {expected_size}, got {actual_size}")

    tmp_path.replace(dest)
    return dest.name, actual_size


def main() -> int:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    PARQUET_2023_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Official CMS 2020-2024 Spending by Drug + official CMS docs + provenance
    static_downloads = [
        (f"{GITHUB_BASE}/archive/medicare-part-d-spending-by-drug.csv", RAW_DIR / "cms_medicare_part_d_spending_by_drug_2020_2024.csv"),
        (f"{GITHUB_BASE}/data/drug-spending.csv", RAW_DIR / "cms_drug_spending_long_2020_2024.csv"),
        (f"{GITHUB_BASE}/archive/cms-data-dictionary.pdf", RAW_DIR / "cms_data_dictionary_spending.pdf"),
        (f"{GITHUB_BASE}/archive/cms-methodology.pdf", RAW_DIR / "cms_methodology_spending.pdf"),
        (f"{GITHUB_BASE}/archive/PROVENANCE.md", RAW_DIR / "CMS_SPENDING_PROVENANCE.md"),
        (f"{HF_RAW_BASE}/drug_atc.parquet", RAW_DIR / "hf_drug_atc.parquet"),
        (f"{HF_RAW_BASE}/state_population.parquet", RAW_DIR / "hf_state_population.parquet"),
    ]
    print("Step 1/2: Downloading official CMS 2020-2024 Drug Spending CSV, PDFs & ATC lookup...")
    for url, dest in static_downloads:
        name, size = download_file(url, dest)
        print(f"  [OK] {name} ({size / (1024 * 1024):.2f} MB)")

    # 2. Fetch Hugging Face 2023 state-partitioned Provider & Drug file manifest
    print("Step 2/2: Fetching 2023 Provider-and-Drug state Parquet manifest...")
    req = urllib.request.Request(HF_TREE_URL, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=30) as resp:
        items = json.loads(resp.read().decode("utf-8"))

    parquet_files = [x for x in items if x.get("type") == "file" and x["path"].endswith(".parquet")]
    total_expected_mb = sum(x["size"] for x in parquet_files) / (1024 * 1024)
    print(f"  Found {len(parquet_files)} state partitions ({total_expected_mb:.2f} MB total). Downloading...")

    tasks = []
    for item in parquet_files:
        rel_path = item["path"]  # e.g. prescribers/year=2023/State=CA/data_0.parquet
        parts = rel_path.split("/")
        state_part = parts[2]  # State=CA
        filename = parts[-1]   # data_0.parquet
        dest = PARQUET_2023_DIR / state_part / filename
        encoded_path = "/".join(urllib.parse.quote(p, safe="") for p in parts)
        url = f"{HF_RAW_BASE}/{encoded_path}"
        tasks.append((url, dest, item["size"], state_part))

    completed = 0
    total_bytes = 0
    with ThreadPoolExecutor(max_workers=6) as pool:
        future_map = {
            pool.submit(download_file, url, dest, size): state_part
            for url, dest, size, state_part in tasks
        }
        for fut in as_completed(future_map):
            state_part = future_map[fut]
            _, actual_size = fut.result()
            completed += 1
            total_bytes += actual_size
            if completed % 10 == 0 or completed == len(tasks):
                print(f"  Progress: {completed}/{len(tasks)} partitions ({total_bytes / (1024 * 1024):.2f} MB)")

    # Remove initial single-state test file if present so raw/ stays tidy
    test_wy = RAW_DIR / "hf_test_WY_2023.parquet"
    if test_wy.exists():
        test_wy.unlink()

    print(f"\nCompleted! Acquired {len(tasks)} state partitions ({total_bytes / (1024 * 1024):.2f} MB) in {PARQUET_2023_DIR}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
