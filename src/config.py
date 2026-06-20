"""Shared configuration and path utilities."""

from __future__ import annotations

import os
from pathlib import Path

import yaml
from dotenv import load_dotenv

load_dotenv()

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = PROJECT_ROOT / "config" / "cities.yaml"

DATA_DIR = Path(os.getenv("DATA_DIR", PROJECT_ROOT / "data"))
RAW_DIR = DATA_DIR / "raw"
STAGING_DIR = DATA_DIR / "staging"
PROCESSED_DIR = DATA_DIR / "processed"
METADATA_DIR = DATA_DIR / "metadata"
OUTPUTS_DIR = PROJECT_ROOT / "outputs"
FIGURES_DIR = OUTPUTS_DIR / "figures"
TABLES_DIR = OUTPUTS_DIR / "tables"
DUCKDB_PATH = Path(os.getenv("DUCKDB_PATH", PROCESSED_DIR / "airbnb.duckdb"))


def load_cities_config() -> dict:
    with open(CONFIG_PATH, encoding="utf-8") as f:
        return yaml.safe_load(f)


def city_raw_dir(city_key: str) -> Path:
    return RAW_DIR / city_key


def city_staging_dir(city_key: str) -> Path:
    return STAGING_DIR / city_key


def city_processed_dir(city_key: str) -> Path:
    return PROCESSED_DIR / city_key


def base_url(city_key: str) -> str:
    cfg = load_cities_config()
    city = cfg["cities"][city_key]
    return (
        f"https://data.insideairbnb.com/{city['country']}/{city['region']}/"
        f"{city['slug']}/{city['scrape_date']}"
    )


def ensure_dirs() -> None:
    for d in [
        RAW_DIR,
        STAGING_DIR,
        PROCESSED_DIR,
        METADATA_DIR,
        FIGURES_DIR,
        TABLES_DIR,
        PROCESSED_DIR,
    ]:
        d.mkdir(parents=True, exist_ok=True)
