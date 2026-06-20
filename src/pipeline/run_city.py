"""Prefect-orchestrated city pipeline with metadata and lineage."""

from __future__ import annotations

import argparse
import json
import logging
from datetime import datetime, timezone

from src.cleaning.standardize import standardize_city
from src.config import METADATA_DIR, city_staging_dir, ensure_dirs, load_cities_config
from src.enrichment.joins import build_unified_master, enrich_city
from src.ingestion.download import download_city
from src.modeling.duckdb_loader import load_all_cities
from src.profiling.profile import profile_city

logger = logging.getLogger(__name__)

LINEAGE = {
    "listings": ["download", "profile", "clean", "enrich", "duckdb_load"],
    "calendar": ["download", "profile", "clean", "enrich", "duckdb_load"],
    "reviews": ["download", "profile", "clean", "enrich", "duckdb_load"],
    "mart_listing_master": ["download", "clean", "enrich", "duckdb_load"],
}


def run_quality_checks(city_key: str) -> dict:
    """Lightweight data quality checks (Great Expectations-style)."""
    import pandas as pd
    from src.config import PROCESSED_DIR

    path = PROCESSED_DIR / city_key / "mart_listing_master.parquet"
    if not path.exists():
        return {"city": city_key, "status": "skipped", "reason": "no master data"}

    df = pd.read_parquet(path)
    checks = {
        "city": city_key,
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "row_count": len(df),
        "checks": {},
    }
    checks["checks"]["pk_unique"] = bool(df["id"].is_unique) if "id" in df.columns else bool(df.index.is_unique)
    if "price_numeric" in df.columns:
        checks["checks"]["price_positive"] = bool((df["price_numeric"].dropna() > 0).all())
        checks["checks"]["price_null_rate"] = float(df["price_numeric"].isna().mean())
    if "latitude" in df.columns:
        checks["checks"]["valid_lat"] = bool(
            df["latitude"].dropna().between(-90, 90).all()
        )
    checks["status"] = "passed" if all(
        v for k, v in checks["checks"].items() if isinstance(v, bool)
    ) else "failed"
    return checks


def run_city_pipeline(city_key: str, force_download: bool = False) -> dict:
    ensure_dirs()
    logger.info("Starting pipeline for %s", city_key)

    steps = {}
    steps["download"] = download_city(city_key, force=force_download)
    steps["profile"] = profile_city(city_key)
    steps["clean"] = standardize_city(city_key)
    listings_staging = city_staging_dir(city_key) / "listings_clean.parquet"
    if not listings_staging.exists():
        raise FileNotFoundError(
            f"Cleaning produced no listings for {city_key}. Check download logs in data/metadata/."
        )
    steps["enrich"] = enrich_city(city_key)
    steps["quality"] = run_quality_checks(city_key)

    result = {
        "city": city_key,
        "completed_at": datetime.now(timezone.utc).isoformat(),
        "steps": steps,
        "lineage": LINEAGE,
    }
    (METADATA_DIR / f"pipeline_{city_key}.json").write_text(
        json.dumps(result, indent=2, default=str), encoding="utf-8"
    )
    return result


def run_all_pipelines(force_download: bool = False) -> list[dict]:
    results = []
    for city_key in load_cities_config()["cities"]:
        results.append(run_city_pipeline(city_key, force_download=force_download))

    build_unified_master()
    load_all_cities()

    summary = {
        "completed_at": datetime.now(timezone.utc).isoformat(),
        "cities": [r["city"] for r in results],
        "lineage": LINEAGE,
    }
    (METADATA_DIR / "pipeline_summary.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )
    return results


def main():
    parser = argparse.ArgumentParser(description="Run Airbnb city data pipeline")
    parser.add_argument("--city", type=str, help="City key from config/cities.yaml")
    parser.add_argument("--all", action="store_true", help="Process all configured cities")
    parser.add_argument("--force-download", action="store_true")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

    if args.all:
        run_all_pipelines(force_download=args.force_download)
    elif args.city:
        run_city_pipeline(args.city, force_download=args.force_download)
        build_unified_master()
        load_all_cities()
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
