"""Generate dataset familiarization docs."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from src.config import METADATA_DIR, PROJECT_ROOT, city_raw_dir, load_cities_config
from src.profiling.profile import profile_dataframe

CITY = "london"


def generate_dataset_overview() -> str:
    cfg = load_cities_config()
    city = cfg["cities"][CITY]
    raw_dir = city_raw_dir(CITY)
    lines = [
        "# Dataset Overview — London (Inside Airbnb)",
        "",
        f"Generated: {datetime.now(timezone.utc).isoformat()}",
        "",
        "## Business domain context",
        "",
        "- **Listing**: A short-term rental property offered on Airbnb.",
        "- **Host**: The account holder managing one or more listings.",
        "- **Review**: Post-stay guest feedback linked to a listing.",
        "- **Calendar**: Daily price and availability snapshot (365-day horizon).",
        "",
        "## Source",
        "",
        f"- Homepage: https://insideairbnb.com/",
        f"- Download: http://data.insideairbnb.com/{city['country']}/{city['region']}/{city['slug']}/{city['scrape_date']}/",
        f"- Currency: {city['currency']}",
        "",
        "## Entity relationships",
        "",
        "```",
        "listings (id PK) ──< calendar (listing_id FK)",
        "listings (id PK) ──< reviews (listing_id FK)",
        "listings.host_id ──> host attributes (embedded in listings)",
        "listings.neighbourhood ──> neighbourhoods.csv / geojson",
        "```",
        "",
        "## File schemas",
        "",
    ]

    for path in sorted(raw_dir.glob("*")):
        if path.suffix not in {".gz", ".csv"} and not str(path).endswith(".csv.gz"):
            continue
        df = pd.read_csv(path, low_memory=False, nrows=5000)
        full = pd.read_csv(path, low_memory=False)
        prof = profile_dataframe(full, path.name)
        lines.append(f"### {path.name}")
        lines.append(f"- Rows: {prof['row_count']:,} | Columns: {prof['column_count']}")
        lines.append(f"- Duplicate rows: {prof['duplicate_rows']}")
        lines.append("")
        lines.append("| Column | Dtype | Null % | Unique |")
        lines.append("|--------|-------|--------|--------|")
        for col, info in list(prof["columns"].items())[:20]:
            lines.append(
                f"| {col} | {info['dtype']} | {info['null_rate']:.1%} | {info['unique_count']} |"
            )
        if len(prof["columns"]) > 20:
            lines.append(f"| ... | {len(prof['columns']) - 20} more columns | | |")
        lines.append("")

    lines.extend([
        "## Limitations",
        "",
        "- Snapshot data, not live; no true booking counts.",
        "- Review text is a sample, not exhaustive.",
        "- Scraping artifacts may cause stale or removed listings to appear.",
        "- Price field may include formatting characters requiring parsing.",
        "",
        "## Assumptions",
        "",
        "- `availability_365` approximates host openness, not realized occupancy.",
        "- `number_of_reviews` proxies cumulative demand.",
        "- Single-city London focus for maximum analytical depth.",
        "",
    ])

    content = "\n".join(lines)
    out = PROJECT_ROOT / "docs" / "dataset_overview.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(content, encoding="utf-8")
    return str(out)


if __name__ == "__main__":
    print(generate_dataset_overview())
