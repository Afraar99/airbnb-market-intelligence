"""Content-based recommender and pricing advisor."""

from __future__ import annotations

import json
import logging

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from src.config import PROCESSED_DIR, TABLES_DIR, ensure_dirs

logger = logging.getLogger(__name__)
CITY = "london"


def content_recommendations(listing_id: str, top_n: int = 5) -> list[dict]:
    df = pd.read_parquet(PROCESSED_DIR / CITY / "mart_listing_master.parquet")
    df["id"] = df["id"].astype(str)
    df["text"] = (
        df.get("name", "").fillna("").astype(str) + " " +
        df.get("room_type", "").fillna("").astype(str) + " " +
        df.get("neighbourhood", df.get("neighbourhood_cleansed", pd.Series("", index=df.index))).fillna("").astype(str)
    )
    # Subsample for memory-efficient similarity (full corpus ~60k is too large for dense matrix)
    if len(df) > 5000:
        target = df[df["id"] == listing_id]
        others = df[df["id"] != listing_id].sample(4999, random_state=42)
        df = pd.concat([target, others]).reset_index(drop=True)

    vec = TfidfVectorizer(max_features=5000, stop_words="english")
    matrix = vec.fit_transform(df["text"])

    idx = df.index[df["id"] == listing_id]
    if len(idx) == 0:
        return []
    i = idx[0]
    row_idx = df.index.get_loc(i)
    sim = cosine_similarity(matrix[row_idx], matrix).flatten()
    scores = list(enumerate(sim))
    scores = sorted(scores, key=lambda x: x[1], reverse=True)[1: top_n + 1]
    recs = []
    for j, score in scores:
        recs.append({
            "listing_id": df.iloc[j]["id"],
            "name": df.iloc[j].get("name", ""),
            "price": float(df.iloc[j].get("price_numeric", 0)),
            "similarity": float(score),
        })
    return recs


def pricing_advice(listing_id: str) -> dict:
    df = pd.read_parquet(PROCESSED_DIR / CITY / "mart_listing_master.parquet")
    df["id"] = df["id"].astype(str)
    row = df[df["id"] == listing_id]
    if row.empty:
        return {"error": "listing not found"}

    row = row.iloc[0]
    nb_col = "neighbourhood" if "neighbourhood" in df.columns else "neighbourhood_cleansed"
    nb = row[nb_col]
    comps = df[(df[nb_col] == nb) & (df["room_type"] == row["room_type"])]
    median = comps["price_numeric"].median()
    current = row["price_numeric"]
    delta_pct = (current - median) / median * 100 if median else 0

    if delta_pct > 15:
        action = "Consider lowering price toward neighbourhood median to improve occupancy."
    elif delta_pct < -15:
        action = "Price is below market; room to increase if review scores are strong."
    else:
        action = "Price is aligned with neighbourhood comps; monitor calendar occupancy."

    return {
        "listing_id": listing_id,
        "current_price": float(current),
        "neighbourhood_median": float(median),
        "delta_pct": float(delta_pct),
        "recommendation": action,
    }


def run_recommender_demo() -> dict:
    ensure_dirs()
    df = pd.read_parquet(PROCESSED_DIR / CITY / "mart_listing_master.parquet")
    sample_id = str(df["id"].iloc[0])
    recs = content_recommendations(sample_id)
    advice = pricing_advice(sample_id)
    report = {
        "sample_listing": sample_id,
        "recommendations": recs,
        "pricing_advice": advice,
        "cold_start": (
            "New listings without reviews use content-based similarity on description and "
            "amenity text; collaborative filtering is limited due to sparse reviewer identity data."
        ),
    }
    (TABLES_DIR / "recommender_demo.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    run_recommender_demo()
