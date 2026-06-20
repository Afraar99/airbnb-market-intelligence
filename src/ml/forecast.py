"""Demand forecasting from calendar data."""

from __future__ import annotations

import json
import logging

import matplotlib.pyplot as plt
import pandas as pd

from src.config import FIGURES_DIR, PROCESSED_DIR, TABLES_DIR, ensure_dirs

logger = logging.getLogger(__name__)
CITY = "london"


def run_forecast() -> dict:
    ensure_dirs()
    cal_path = PROCESSED_DIR / CITY / "calendar_enriched.parquet"
    if not cal_path.exists():
        return {"status": "skipped"}

    cal = pd.read_parquet(cal_path)
    cal["date"] = pd.to_datetime(cal["date"])
    daily = cal.groupby("date").agg(occupancy=("available", lambda x: 1 - x.mean())).reset_index()
    daily = daily.set_index("date").asfreq("D").interpolate()

    try:
        from prophet import Prophet
        prophet_df = daily.reset_index().rename(columns={"date": "ds", "occupancy": "y"})
        m = Prophet(yearly_seasonality=True, weekly_seasonality=True)
        m.fit(prophet_df)
        future = m.make_future_dataframe(periods=30)
        forecast = m.predict(future)
        forecast[["ds", "yhat", "yhat_lower", "yhat_upper"]].to_csv(TABLES_DIR / "occupancy_forecast.csv", index=False)
        fig = m.plot(forecast)
        fig.savefig(FIGURES_DIR / "06_forecast.png", dpi=150, bbox_inches="tight")
        plt.close()
        method = "Prophet"
    except ImportError:
        daily["forecast"] = daily["occupancy"].rolling(7, min_periods=1).mean()
        daily.to_csv(TABLES_DIR / "occupancy_forecast.csv")
        daily[["occupancy", "forecast"]].plot(figsize=(12, 5), title="Occupancy Trend + 7-day MA")
        plt.tight_layout()
        plt.savefig(FIGURES_DIR / "06_forecast.png", dpi=150)
        plt.close()
        method = "7-day moving average (Prophet not installed)"

    report = {
        "method": method,
        "limitation": (
            "Calendar availability is a proxy, not true bookings. Two-sided marketplace dynamics "
            "mean supply-side availability changes may not reflect demand shocks."
        ),
    }
    (TABLES_DIR / "forecast_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    run_forecast()
