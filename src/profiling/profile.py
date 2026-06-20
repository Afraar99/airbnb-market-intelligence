"""Data profiling and quality reporting."""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from src.config import METADATA_DIR, TABLES_DIR, city_raw_dir, ensure_dirs

logger = logging.getLogger(__name__)


def _read_csv(path: Path) -> pd.DataFrame:
    if path.suffix == ".gz" or str(path).endswith(".csv.gz"):
        return pd.read_csv(path, low_memory=False)
    return pd.read_csv(path, low_memory=False)


def profile_dataframe(df: pd.DataFrame, name: str) -> dict:
    profile = {
        "dataset": name,
        "row_count": len(df),
        "column_count": len(df.columns),
        "columns": {},
        "duplicate_rows": int(df.duplicated().sum()),
    }
    for col in df.columns:
        series = df[col]
        null_rate = float(series.isna().mean())
        col_info = {
            "dtype": str(series.dtype),
            "null_rate": null_rate,
            "unique_count": int(series.nunique(dropna=True)),
        }
        if pd.api.types.is_numeric_dtype(series):
            col_info.update(
                {
                    "min": float(series.min()) if series.notna().any() else None,
                    "max": float(series.max()) if series.notna().any() else None,
                    "mean": float(series.mean()) if series.notna().any() else None,
                    "std": float(series.std()) if series.notna().any() else None,
                }
            )
        else:
            sample = series.dropna().astype(str).head(3).tolist()
            col_info["sample_values"] = sample
        profile["columns"][col] = col_info
    return profile


def detect_listing_duplicates(df: pd.DataFrame) -> dict:
    if "id" not in df.columns:
        return {"deterministic_duplicates": 0}
    dup_ids = df[df.duplicated(subset=["id"], keep=False)]
    return {
        "deterministic_duplicates": int(df.duplicated(subset=["id"]).sum()),
        "duplicate_id_samples": dup_ids["id"].head(10).tolist(),
    }


def detect_price_outliers(df: pd.DataFrame) -> dict:
    if "price" not in df.columns:
        return {}
    prices = pd.to_numeric(
        df["price"].astype(str).str.replace(r"[^\d.]", "", regex=True), errors="coerce"
    )
    q1, q3 = prices.quantile([0.25, 0.75])
    iqr = q3 - q1
    lower, upper = q1 - 1.5 * iqr, q3 + 1.5 * iqr
    outliers = prices[(prices < lower) | (prices > upper)]
    return {
        "outlier_count": int(outliers.notna().sum()),
        "negative_or_zero": int((prices <= 0).sum()),
        "p99": float(prices.quantile(0.99)) if prices.notna().any() else None,
    }


def validate_domain_rules(df: pd.DataFrame) -> dict:
    issues = {}
    if "latitude" in df.columns and "longitude" in df.columns:
        lat = pd.to_numeric(df["latitude"], errors="coerce")
        lon = pd.to_numeric(df["longitude"], errors="coerce")
        issues["invalid_coordinates"] = int(
            ((lat < -90) | (lat > 90) | (lon < -180) | (lon > 180)).sum()
        )
    if "review_scores_rating" in df.columns:
        scores = pd.to_numeric(df["review_scores_rating"], errors="coerce")
        issues["invalid_review_scores"] = int(((scores < 0) | (scores > 100)).sum())
    if "availability_365" in df.columns:
        avail = pd.to_numeric(df["availability_365"], errors="coerce")
        issues["invalid_availability"] = int(((avail < 0) | (avail > 365)).sum())
    return issues


def profile_city(city_key: str) -> dict:
    ensure_dirs()
    raw_dir = city_raw_dir(city_key)
    report = {
        "city": city_key,
        "profiled_at": datetime.now(timezone.utc).isoformat(),
        "files": {},
    }

    for path in sorted(raw_dir.glob("*")):
        if path.suffix not in {".gz", ".csv", ".geojson"} and not str(path).endswith(".csv.gz"):
            continue
        try:
            if path.suffix == ".geojson":
                continue
            df = _read_csv(path)
            file_report = profile_dataframe(df, path.name)
            if "listings" in path.name:
                file_report["duplicates"] = detect_listing_duplicates(df)
                file_report["price_outliers"] = detect_price_outliers(df)
                file_report["domain_validation"] = validate_domain_rules(df)
            report["files"][path.name] = file_report
        except Exception as exc:
            logger.error("Failed profiling %s: %s", path, exc)
            report["files"][path.name] = {"error": str(exc)}

    out = METADATA_DIR / f"profile_{city_key}.json"
    out.write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
    TABLES_DIR.mkdir(parents=True, exist_ok=True)
    summary_rows = []
    for fname, finfo in report["files"].items():
        if "row_count" in finfo:
            summary_rows.append(
                {"city": city_key, "file": fname, "rows": finfo["row_count"], "cols": finfo["column_count"]}
            )
    if summary_rows:
        pd.DataFrame(summary_rows).to_csv(TABLES_DIR / f"profile_summary_{city_key}.csv", index=False)
    return report


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    from src.config import load_cities_config

    for city in load_cities_config()["cities"]:
        profile_city(city)
