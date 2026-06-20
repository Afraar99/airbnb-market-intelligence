"""DuckDB star schema loader and analytical mart."""

from __future__ import annotations

import logging
from pathlib import Path

import duckdb
import pandas as pd

from src.config import DUCKDB_PATH, PROCESSED_DIR, ensure_dirs, load_cities_config

logger = logging.getLogger(__name__)

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS dim_date (
    date_key DATE PRIMARY KEY,
    year INTEGER,
    month INTEGER,
    day INTEGER,
    day_of_week INTEGER,
    is_weekend BOOLEAN
);

CREATE TABLE IF NOT EXISTS dim_neighbourhood (
    neighbourhood_key INTEGER PRIMARY KEY,
    city VARCHAR,
    neighbourhood_name VARCHAR
);

CREATE TABLE IF NOT EXISTS dim_host (
    host_id VARCHAR PRIMARY KEY,
    host_name VARCHAR,
    host_since DATE,
    host_is_superhost BOOLEAN,
    host_response_rate DOUBLE,
    host_listings_count INTEGER,
    city VARCHAR
);

CREATE TABLE IF NOT EXISTS dim_listing (
    listing_id VARCHAR PRIMARY KEY,
    listing_name VARCHAR,
    room_type VARCHAR,
    property_type VARCHAR,
    accommodates INTEGER,
    bedrooms DOUBLE,
    beds DOUBLE,
    latitude DOUBLE,
    longitude DOUBLE,
    neighbourhood_key INTEGER,
    host_id VARCHAR,
    city VARCHAR
);

CREATE TABLE IF NOT EXISTS fact_calendar (
    listing_id VARCHAR,
    date_key DATE,
    price DOUBLE,
    available INTEGER,
    city VARCHAR,
    PRIMARY KEY (listing_id, date_key)
);

CREATE TABLE IF NOT EXISTS fact_review (
    review_id VARCHAR PRIMARY KEY,
    listing_id VARCHAR,
    date_key DATE,
    reviewer_id VARCHAR,
    comments TEXT,
    city VARCHAR
);

CREATE TABLE IF NOT EXISTS mart_listing_master (
    listing_id VARCHAR PRIMARY KEY,
    city VARCHAR,
    price_numeric DOUBLE,
    room_type VARCHAR,
    neighbourhood VARCHAR,
    review_scores_rating DOUBLE,
    number_of_reviews INTEGER,
    host_is_superhost VARCHAR,
    occupancy_rate DOUBLE,
    estimated_revenue DOUBLE,
    host_tenure_years DOUBLE,
    price_per_bedroom DOUBLE,
    nb_median_price DOUBLE,
    latitude DOUBLE,
    longitude DOUBLE
);
"""


def get_connection() -> duckdb.DuckDBPyConnection:
    ensure_dirs()
    DUCKDB_PATH.parent.mkdir(parents=True, exist_ok=True)
    return duckdb.connect(str(DUCKDB_PATH))


def _bool_from_str(val) -> bool | None:
    if pd.isna(val):
        return None
    return str(val).lower() in {"t", "true", "1", "yes"}


def load_city_to_duckdb(city_key: str, conn: duckdb.DuckDBPyConnection | None = None) -> None:
    close = False
    if conn is None:
        conn = get_connection()
        close = True

    conn.execute(SCHEMA_SQL)

    master_path = PROCESSED_DIR / city_key / "mart_listing_master.parquet"
    if not master_path.exists():
        logger.warning("No master parquet for %s", city_key)
        if close:
            conn.close()
        return

    master = pd.read_parquet(master_path)
    nb_col = "neighbourhood" if "neighbourhood" in master.columns else "neighbourhood_cleansed"

    neighbourhoods = (
        master[[nb_col, "city"]].drop_duplicates().reset_index(drop=True)
    )
    neighbourhoods["neighbourhood_key"] = neighbourhoods.index + 1
    nb_map = dict(zip(neighbourhoods[nb_col], neighbourhoods["neighbourhood_key"]))

    conn.execute("DELETE FROM dim_neighbourhood WHERE city = ?", [city_key])
    conn.register("nb_tmp", neighbourhoods.rename(columns={nb_col: "neighbourhood_name"}))
    conn.execute(
        "INSERT INTO dim_neighbourhood SELECT neighbourhood_key, city, neighbourhood_name FROM nb_tmp"
    )

    hosts = master[
        ["host_id", "host_name", "host_since", "host_is_superhost", "host_response_rate",
         "calculated_host_listings_count", "city"]
    ].drop_duplicates(subset=["host_id"])
    hosts = hosts.rename(columns={"calculated_host_listings_count": "host_listings_count"})
    hosts["host_is_superhost"] = hosts["host_is_superhost"].map(_bool_from_str)

    conn.execute("DELETE FROM dim_host WHERE city = ?", [city_key])
    conn.register("host_tmp", hosts)
    conn.execute(
        """INSERT INTO dim_host
           SELECT host_id, host_name, host_since, host_is_superhost,
                  TRY_CAST(REPLACE(host_response_rate, '%', '') AS DOUBLE),
                  host_listings_count, city FROM host_tmp"""
    )

    listings = master.copy()
    listings["listing_id"] = listings["id"].astype(str)
    listings["neighbourhood_key"] = listings[nb_col].map(nb_map)

    conn.execute("DELETE FROM dim_listing WHERE city = ?", [city_key])
    conn.register(
        "listing_tmp",
        listings[
            ["listing_id", "name", "room_type", "property_type", "accommodates",
             "bedrooms", "beds", "latitude", "longitude", "neighbourhood_key", "host_id", "city"]
        ].rename(columns={"name": "listing_name"}),
    )
    conn.execute(
        """INSERT INTO dim_listing
           SELECT listing_id, listing_name, room_type, property_type, accommodates,
                  bedrooms, beds, latitude, longitude, neighbourhood_key, host_id, city
           FROM listing_tmp"""
    )

    mart = listings.assign(
        neighbourhood=listings[nb_col],
        price_numeric=listings.get("price_numeric"),
        number_of_reviews=listings.get("number_of_reviews"),
        occupancy_rate=listings.get("occupancy_rate"),
        estimated_revenue=listings.get("estimated_revenue"),
        host_tenure_years=listings.get("host_tenure_years"),
        price_per_bedroom=listings.get("price_per_bedroom"),
        nb_median_price=listings.get("nb_median_price"),
    )[
        [
            "listing_id", "city", "price_numeric", "room_type", "neighbourhood",
            "review_scores_rating", "number_of_reviews", "host_is_superhost",
            "occupancy_rate", "estimated_revenue", "host_tenure_years",
            "price_per_bedroom", "nb_median_price", "latitude", "longitude",
        ]
    ]

    conn.execute("DELETE FROM mart_listing_master WHERE city = ?", [city_key])
    conn.register("mart_tmp", mart)
    conn.execute("INSERT INTO mart_listing_master SELECT * FROM mart_tmp")

    cal_path = PROCESSED_DIR / city_key / "calendar_enriched.parquet"
    if cal_path.exists():
        cal = pd.read_parquet(cal_path)
        cal["date_key"] = pd.to_datetime(cal["date"]).dt.date
        conn.execute("DELETE FROM fact_calendar WHERE city = ?", [city_key])
        conn.register("cal_tmp", cal[["listing_id", "date_key", "price", "available", "city"]])
        conn.execute(
            "INSERT INTO fact_calendar SELECT listing_id, date_key, price, available, city FROM cal_tmp"
        )

        dates = pd.DataFrame({"date_key": pd.to_datetime(cal["date"]).dt.date.unique()})
        dates["year"] = pd.to_datetime(dates["date_key"]).dt.year
        dates["month"] = pd.to_datetime(dates["date_key"]).dt.month
        dates["day"] = pd.to_datetime(dates["date_key"]).dt.day
        dates["day_of_week"] = pd.to_datetime(dates["date_key"]).dt.dayofweek
        dates["is_weekend"] = dates["day_of_week"].isin([5, 6])
        conn.register("date_tmp", dates)
        conn.execute(
            """INSERT OR IGNORE INTO dim_date
               SELECT date_key, year, month, day, day_of_week, is_weekend FROM date_tmp"""
        )

    rev_path = PROCESSED_DIR / city_key / "reviews_enriched.parquet"
    if rev_path.exists():
        rev = pd.read_parquet(rev_path)
        rev["date_key"] = pd.to_datetime(rev["date"]).dt.date
        rev["review_id"] = rev["id"].astype(str)
        conn.execute("DELETE FROM fact_review WHERE city = ?", [city_key])
        conn.register("rev_tmp", rev[["review_id", "listing_id", "date_key", "reviewer_id", "comments", "city"]])
        conn.execute(
            """INSERT INTO fact_review
               SELECT review_id, listing_id, date_key, reviewer_id, comments, city FROM rev_tmp"""
        )

    if close:
        conn.close()
    logger.info("Loaded %s into DuckDB", city_key)


def load_all_cities() -> None:
    conn = get_connection()
    for city_key in load_cities_config()["cities"]:
        load_city_to_duckdb(city_key, conn)
    conn.close()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    load_all_cities()
