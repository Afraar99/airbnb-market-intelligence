"""Download Inside Airbnb city datasets with retry logic."""

from __future__ import annotations

import hashlib
import json
import logging
import time
from datetime import datetime, timezone
from pathlib import Path

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from src.config import METADATA_DIR, base_url, city_raw_dir, ensure_dirs, load_cities_config

logger = logging.getLogger(__name__)


def _session() -> requests.Session:
    session = requests.Session()
    session.headers.update({
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "Referer": "https://insideairbnb.com/",
    })
    retries = Retry(total=5, backoff_factor=1, status_forcelist=[429, 500, 502, 503, 504])
    session.mount("https://", HTTPAdapter(max_retries=retries))
    session.mount("http://", HTTPAdapter(max_retries=retries))
    return session


def _file_hash(path: Path) -> str:
    h = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def download_city(city_key: str, force: bool = False) -> dict:
    """Download all configured files for a city. Returns metadata dict."""
    ensure_dirs()
    cfg = load_cities_config()
    files = cfg.get("files", [])
    out_dir = city_raw_dir(city_key)
    out_dir.mkdir(parents=True, exist_ok=True)
    url_base = base_url(city_key)
    session = _session()

    results = {"city": city_key, "files": [], "downloaded_at": datetime.now(timezone.utc).isoformat()}

    for filename in files:
        dest = out_dir / filename
        url = f"{url_base}/data/{filename}"
        if dest.exists() and not force:
            logger.info("Skipping existing %s", dest)
            results["files"].append(
                {"file": filename, "status": "cached", "path": str(dest), "md5": _file_hash(dest)}
            )
            continue

        logger.info("Downloading %s", url)
        for attempt in range(3):
            try:
                resp = session.get(url, timeout=120, stream=True)
                resp.raise_for_status()
                with open(dest, "wb") as f:
                    for chunk in resp.iter_content(chunk_size=1024 * 1024):
                        if chunk:
                            f.write(chunk)
                results["files"].append(
                    {"file": filename, "status": "downloaded", "path": str(dest), "md5": _file_hash(dest)}
                )
                break
            except Exception as exc:
                logger.warning("Attempt %d failed for %s: %s", attempt + 1, filename, exc)
                time.sleep(2 ** attempt)
        else:
            results["files"].append({"file": filename, "status": "failed", "url": url})

    meta_path = METADATA_DIR / f"download_{city_key}.json"
    meta_path.write_text(json.dumps(results, indent=2), encoding="utf-8")
    return results


def download_all_cities(force: bool = False) -> list[dict]:
    cfg = load_cities_config()
    return [download_city(city_key, force=force) for city_key in cfg["cities"]]


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    download_all_cities()
