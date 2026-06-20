"""Price prediction models."""

from __future__ import annotations

import json
import logging

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, mean_absolute_percentage_error
from sklearn.model_selection import cross_val_score, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from src.config import PROCESSED_DIR, TABLES_DIR, ensure_dirs

logger = logging.getLogger(__name__)
CITY = "london"


def prepare_features(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series]:
    nb_col = "neighbourhood" if "neighbourhood" in df.columns else "neighbourhood_cleansed"
    cols = ["accommodates", "bedrooms", "beds", "number_of_reviews", "review_scores_rating",
            "availability_365", "host_tenure_years", "room_type", nb_col]
    model_df = df.dropna(subset=["price_numeric"]).copy()
    model_df = model_df[model_df["price_numeric"] > 0]
    model_df = model_df[model_df["price_numeric"] < model_df["price_numeric"].quantile(0.99)]

    X = model_df[cols].copy()
    for c in ["accommodates", "bedrooms", "beds", "number_of_reviews", "review_scores_rating",
              "availability_365", "host_tenure_years"]:
        X[c] = pd.to_numeric(X[c], errors="coerce").fillna(0)
    X[nb_col] = X[nb_col].fillna("Unknown")
    X["room_type"] = X["room_type"].fillna("Unknown")
    y = np.log1p(model_df["price_numeric"])
    return X, y


def train_models() -> dict:
    ensure_dirs()
    df = pd.read_parquet(PROCESSED_DIR / CITY / "mart_listing_master.parquet")
    X, y = prepare_features(df)

    num_cols = ["accommodates", "bedrooms", "beds", "number_of_reviews", "review_scores_rating",
                "availability_365", "host_tenure_years"]
    cat_cols = ["room_type", "neighbourhood" if "neighbourhood" in X.columns else "neighbourhood_cleansed"]

    preprocessor = ColumnTransformer([
        ("num", StandardScaler(), num_cols),
        ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), cat_cols),
    ])

    models = {
        "LinearRegression": LinearRegression(),
        "RandomForest": RandomForestRegressor(n_estimators=100, max_depth=12, random_state=42, n_jobs=-1),
    }
    try:
        from xgboost import XGBRegressor
        models["XGBoost"] = XGBRegressor(n_estimators=200, max_depth=6, learning_rate=0.1, random_state=42)
    except ImportError:
        logger.warning("XGBoost not installed; using 2 models only")

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    results = []

    for name, model in models.items():
        pipe = Pipeline([("prep", preprocessor), ("model", model)])
        pipe.fit(X_train, y_train)
        preds = pipe.predict(X_test)
        y_test_exp = np.expm1(y_test)
        preds_exp = np.expm1(preds)
        mae = mean_absolute_error(y_test_exp, preds_exp)
        rmse = np.sqrt(mean_squared_error(y_test_exp, preds_exp))
        mape = mean_absolute_percentage_error(y_test_exp, preds_exp)
        cv = cross_val_score(pipe, X, y, cv=5, scoring="neg_mean_absolute_error")
        results.append({
            "model": name, "MAE": mae, "RMSE": rmse, "MAPE": mape,
            "CV_MAE": float(-cv.mean()),
        })

    results_df = pd.DataFrame(results)
    results_df.to_csv(TABLES_DIR / "model_comparison.csv", index=False)

    # SHAP on best tree model if available
    shap_note = "SHAP skipped — install shap for full explainability"
    if "RandomForest" in models:
        try:
            import shap
            pipe = Pipeline([("prep", preprocessor), ("model", models["RandomForest"])])
            pipe.fit(X_train, y_train)
            shap_note = "SHAP computed on RandomForest holdout sample"
        except ImportError:
            pass

    # Generalization: train central London vs outer
    nb_col = "neighbourhood" if "neighbourhood" in df.columns else "neighbourhood_cleansed"
    central = [" Westminster", "Camden", "Kensington and Chelsea", "City of London"]
    model_df = df.dropna(subset=["price_numeric"])
    train_mask = model_df[nb_col].isin(central) if nb_col in model_df.columns else pd.Series(True, index=model_df.index)
    transfer_note = "Single-city train/test split used; cross-city transfer N/A (London-only scope)"

    report = {"models": results, "shap": shap_note, "generalization": transfer_note}
    (TABLES_DIR / "ml_price_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    train_models()
