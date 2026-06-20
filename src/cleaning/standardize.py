"""Data cleaning and standardization."""

from __future__ import annotations

import json
import logging
import re
from datetime import datetime, timezone

import numpy as np
import pandas as pd

from src.config import METADATA_DIR, city_raw_dir, city_staging_dir, ensure_dirs

logger = logging.getLogger(__name__)

ROOM_TYPE_MAP = {
    "entire home/apt": "Entire home/apt",
    "private room": "Private room",
    "shared room": "Shared room",
    "hotel room": "Hotel room",
}


def parse_price(series: pd.Series) -> pd.Series:
    cleaned = series.astype(str).str.replace(r"[^\d.,]", "", regex=True)
    cleaned = cleaned.str.replace(",", "", regex=False)
    return pd.to_numeric(cleaned, errors="coerce")


def normalize_room_type(series: pd.Series) -> pd.Series:
    return series.astype(str).str.strip().str.lower().map(ROOM_TYPE_MAP).fillna(series)


def clean_listings(df: pd.DataFrame, city_key: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    df = df.copy()
    df["city"] = city_key

    if "price" in df.columns:
        df["price_numeric"] = parse_price(df["price"])
    if "room_type" in df.columns:
        df["room_type"] = normalize_room_type(df["room_type"])
    if "last_review" in df.columns:
        df["last_review"] = pd.to_datetime(df["last_review"], errors="coerce")
    if "host_since" in df.columns:
        df["host_since"] = pd.to_datetime(df["host_since"], errors="coerce")
        df["host_tenure_years"] = (
            (pd.Timestamp.utcnow().tz_localize(None) - df["host_since"]).dt.days / 365.25
        )

    numeric_cols = ["latitude", "longitude", "availability_365", "number_of_reviews",
                    "review_scores_rating", "bedrooms", "beds", "accommodates"]
    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    if "bedrooms" in df.columns and "price_numeric" in df.columns:
        df["price_per_bedroom"] = df["price_numeric"] / df["bedrooms"].replace(0, np.nan)

    quarantine_reasons = []
    if "price_numeric" in df.columns:
        quarantine_reasons.append(df["price_numeric"].isna() | (df["price_numeric"] <= 0))
    if "latitude" in df.columns:
        quarantine_reasons.append(
            df["latitude"].isna()
            | (df["latitude"] < -90)
            | (df["latitude"] > 90)
            | df["longitude"].isna()
            | (df["longitude"] < -180)
            | (df["longitude"] > 180)
        )

    if quarantine_reasons:
        invalid_mask = quarantine_reasons[0]
        for m in quarantine_reasons[1:]:
            invalid_mask = invalid_mask | m
    else:
        invalid_mask = pd.Series(False, index=df.index)

    quarantine = df[invalid_mask].copy()
    if len(quarantine):
        quarantine["quarantine_reason"] = "validation_failed"

    if "id" in df.columns:
        clean = df[~invalid_mask].drop_duplicates(subset=["id"], keep="first").copy()
        dup_quarantine = df[df.duplicated(subset=["id"], keep=False) & ~invalid_mask].copy()
        if len(dup_quarantine):
            dup_quarantine["quarantine_reason"] = "duplicate_id"
            quarantine = pd.concat([quarantine, dup_quarantine], ignore_index=True)
    else:
        clean = df[~invalid_mask].copy()
    return clean, quarantine


def clean_calendar(df: pd.DataFrame, city_key: str) -> pd.DataFrame:
    df = df.copy()
    df["city"] = city_key
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df["price"] = parse_price(df["price"]) if df["price"].dtype == object else pd.to_numeric(df["price"], errors="coerce")
    df["available"] = df["available"].map({"t": 1, "f": 0, True: 1, False: 0}).fillna(df["available"])
    df["available"] = pd.to_numeric(df["available"], errors="coerce").fillna(0).astype(int)
    df["listing_id"] = df["listing_id"].astype(str)
    return df.dropna(subset=["date", "listing_id"])


def clean_reviews(df: pd.DataFrame, city_key: str) -> pd.DataFrame:
    df = df.copy()
    df["city"] = city_key
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df["listing_id"] = df["listing_id"].astype(str)
    return df.dropna(subset=["listing_id"])


def standardize_city(city_key: str) -> dict:
    ensure_dirs()
    raw_dir = city_raw_dir(city_key)
    staging_dir = city_staging_dir(city_key)
    staging_dir.mkdir(parents=True, exist_ok=True)

    stats = {"city": city_key, "cleaned_at": datetime.now(timezone.utc).isoformat(), "files": {}}

    listings_path = raw_dir / "listings.csv.gz"
    if listings_path.exists():
        listings = pd.read_csv(listings_path, low_memory=False)
        clean, quarantine = clean_listings(listings, city_key)
        clean.to_parquet(staging_dir / "listings_clean.parquet", index=False)
        quarantine.to_parquet(staging_dir / "listings_quarantine.parquet", index=False)
        stats["files"]["listings"] = {"clean_rows": len(clean), "quarantine_rows": len(quarantine)}

    calendar_path = raw_dir / "calendar.csv.gz"
    if calendar_path.exists():
        calendar = pd.read_csv(calendar_path, low_memory=False)
        clean_cal = clean_calendar(calendar, city_key)
        clean_cal.to_parquet(staging_dir / "calendar_clean.parquet", index=False)
        stats["files"]["calendar"] = {"clean_rows": len(clean_cal)}

    reviews_path = raw_dir / "reviews.csv.gz"
    if reviews_path.exists():
        reviews = pd.read_csv(reviews_path, low_memory=False)
        clean_rev = clean_reviews(reviews, city_key)
        clean_rev.to_parquet(staging_dir / "reviews_clean.parquet", index=False)
        stats["files"]["reviews"] = {"clean_rows": len(clean_rev)}

    neighbourhoods_path = raw_dir / "neighbourhoods.csv"
    if neighbourhoods_path.exists():
        nb = pd.read_csv(neighbourhoods_path)
        nb["city"] = city_key
        nb.to_parquet(staging_dir / "neighbourhoods_clean.parquet", index=False)

    meta_path = METADATA_DIR / f"clean_{city_key}.json"
    meta_path.write_text(json.dumps(stats, indent=2), encoding="utf-8")
    return stats
