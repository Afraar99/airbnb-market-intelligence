"""Enrichment joins and derived metrics."""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone

import numpy as np
import pandas as pd

from src.config import METADATA_DIR, PROCESSED_DIR, city_staging_dir, ensure_dirs

logger = logging.getLogger(__name__)


def build_listing_master(city_key: str) -> pd.DataFrame:
    staging = city_staging_dir(city_key)
    listings = pd.read_parquet(staging / "listings_clean.parquet")

    review_summary = None
    reviews_path = staging / "reviews_clean.parquet"
    if reviews_path.exists():
        reviews = pd.read_parquet(reviews_path)
        review_summary = (
            reviews.groupby("listing_id")
            .agg(
                review_count=("id", "count"),
                last_review_date=("date", "max"),
                review_frequency=("date", lambda x: len(x) / max((x.max() - x.min()).days, 1) * 365),
            )
            .reset_index()
        )
        review_summary["listing_id"] = review_summary["listing_id"].astype(str)

    calendar_summary = None
    calendar_path = staging / "calendar_clean.parquet"
    if calendar_path.exists():
        calendar = pd.read_parquet(calendar_path)
        calendar["booked"] = 1 - calendar["available"]
        calendar_summary = (
            calendar.groupby("listing_id")
            .agg(
                occupancy_rate=("booked", "mean"),
                avg_calendar_price=("price", "mean"),
                estimated_revenue=("price", lambda x: x.sum()),
                calendar_days=("date", "count"),
            )
            .reset_index()
        )
        calendar_summary["listing_id"] = calendar_summary["listing_id"].astype(str)

    listings["id"] = listings["id"].astype(str)
    master = listings.copy()

    if review_summary is not None:
        master = master.merge(review_summary, left_on="id", right_on="listing_id", how="left")
        master.drop(columns=["listing_id"], inplace=True, errors="ignore")

    if calendar_summary is not None:
        master = master.merge(calendar_summary, left_on="id", right_on="listing_id", how="left")
        master.drop(columns=["listing_id"], inplace=True, errors="ignore")

    nb_col = "neighbourhood" if "neighbourhood" in master.columns else "neighbourhood_cleansed"
    if nb_col in master.columns and "price_numeric" in master.columns:
        nb_agg = (
            master.groupby(nb_col)
            .agg(
                nb_median_price=("price_numeric", "median"),
                nb_listing_density=("id", "count"),
                nb_avg_rating=("review_scores_rating", "mean"),
            )
            .reset_index()
        )
        master = master.merge(nb_agg, on=nb_col, how="left")

    return master


def enrich_city(city_key: str) -> dict:
    ensure_dirs()
    master = build_listing_master(city_key)
    out_dir = PROCESSED_DIR / city_key
    out_dir.mkdir(parents=True, exist_ok=True)
    master.to_parquet(out_dir / "mart_listing_master.parquet", index=False)

    reviews_path = city_staging_dir(city_key) / "reviews_clean.parquet"
    if reviews_path.exists():
        pd.read_parquet(reviews_path).to_parquet(out_dir / "reviews_enriched.parquet", index=False)

    calendar_path = city_staging_dir(city_key) / "calendar_clean.parquet"
    if calendar_path.exists():
        pd.read_parquet(calendar_path).to_parquet(out_dir / "calendar_enriched.parquet", index=False)

    stats = {
        "city": city_key,
        "enriched_at": datetime.now(timezone.utc).isoformat(),
        "listing_master_rows": len(master),
        "columns": list(master.columns),
    }
    (METADATA_DIR / f"enrich_{city_key}.json").write_text(json.dumps(stats, indent=2), encoding="utf-8")
    return stats


def build_unified_master() -> pd.DataFrame:
    """Harmonized cross-city master dataset."""
    ensure_dirs()
    frames = []
    from src.config import load_cities_config

    for city_key in load_cities_config()["cities"]:
        path = PROCESSED_DIR / city_key / "mart_listing_master.parquet"
        if path.exists():
            df = pd.read_parquet(path)
            df["city_key"] = city_key
            frames.append(df)

    if not frames:
        return pd.DataFrame()

    unified = pd.concat(frames, ignore_index=True, sort=False)
    unified.to_parquet(PROCESSED_DIR / "unified_listing_master.parquet", index=False)
    return unified
