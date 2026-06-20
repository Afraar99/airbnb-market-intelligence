import pandas as pd
import pytest

from src.cleaning.standardize import clean_listings, parse_price


def test_parse_price():
    s = pd.Series(["$1,234", "£99", "100"])
    result = parse_price(s)
    assert result.iloc[0] == 1234
    assert result.iloc[1] == 99
    assert result.iloc[2] == 100


def test_clean_listings_removes_invalid():
    df = pd.DataFrame({
        "id": [1, 2, 3],
        "price": ["100", "0", "200"],
        "latitude": [51.5, 51.5, 200],
        "longitude": [-0.1, -0.1, -0.1],
        "room_type": ["Entire home/apt", "Private room", "Entire home/apt"],
    })
    clean, quarantine = clean_listings(df, "london")
    assert len(clean) == 1
    assert len(quarantine) == 2


def test_config_loads_single_city():
    from src.config import load_cities_config
    cfg = load_cities_config()
    assert list(cfg["cities"].keys()) == ["london"]
