"""Clustering and segmentation."""

from __future__ import annotations

import json
import logging

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

from src.config import FIGURES_DIR, PROCESSED_DIR, TABLES_DIR, ensure_dirs

logger = logging.getLogger(__name__)
CITY = "london"


def run_clustering() -> dict:
    ensure_dirs()
    df = pd.read_parquet(PROCESSED_DIR / CITY / "mart_listing_master.parquet")
    features = df[["price_numeric", "accommodates", "number_of_reviews", "availability_365",
                   "review_scores_rating"]].dropna()
    scaler = StandardScaler()
    X = scaler.fit_transform(features)

    best_k, best_score = 3, -1
    for k in range(3, 8):
        km = KMeans(n_clusters=k, random_state=42, n_init=10)
        labels = km.fit_predict(X)
        score = silhouette_score(X, labels)
        if score > best_score:
            best_k, best_score = k, score

    km = KMeans(n_clusters=best_k, random_state=42, n_init=10)
    features = features.copy()
    features["cluster"] = km.fit_predict(X)

    profiles = features.groupby("cluster").mean()
    profiles.to_csv(TABLES_DIR / "listing_clusters.csv")

    plt.figure(figsize=(8, 6))
    sns.scatterplot(
        data=features.sample(min(3000, len(features)), random_state=42),
        x="price_numeric", y="number_of_reviews", hue="cluster", palette="Set2", alpha=0.5,
    )
    plt.title("Listing Segments — London")
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "06_clustering.png", dpi=150)
    plt.close()

    report = {
        "optimal_clusters": best_k,
        "silhouette_score": float(best_score),
        "profiles": profiles.to_dict(),
        "business": (
            "Clusters separate budget high-volume listings from premium low-availability properties. "
            "Revenue teams can tailor acquisition and host tooling per segment."
        ),
    }
    (TABLES_DIR / "clustering_report.json").write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
    return report


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    run_clustering()
