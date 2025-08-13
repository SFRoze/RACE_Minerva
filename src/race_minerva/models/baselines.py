from __future__ import annotations
from dataclasses import dataclass
from typing import Tuple

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression


@dataclass
class PaceModelResult:
    model: LinearRegression
    features: list[str]


def fit_linear_pace(df: pd.DataFrame) -> PaceModelResult:
    """Baseline linear model using enriched features.

    lap_time_s ~ tire_age_laps + drs_frac + delta_roll5_min_s + avg_speed_kph + compound dummies (+ track_c if present)
    """
    cand = [
        "tire_age_laps",
        "drs_frac",
        "delta_roll5_min_s",
        "avg_speed_kph",
        "track_c",
    ]
    cols = [c for c in cand if c in df.columns]
    # Add compound one-hot
    Xdf = df.copy()
    if "tire_compound" in Xdf.columns:
        Xdf = pd.get_dummies(Xdf, columns=["tire_compound"], prefix="compound", dummy_na=False)
    used_cols = cols + [c for c in Xdf.columns if c.startswith("compound_")]
    df_ = Xdf.dropna(subset=["lap_time_s"] + used_cols).copy()
    if len(df_) < 10 or not used_cols:
        raise ValueError("Insufficient data for baseline pace model")
    X = df_[used_cols].values
    y = df_["lap_time_s"].values
    model = LinearRegression().fit(X, y)
    return PaceModelResult(model=model, features=used_cols)


def predict_lap_time(result: PaceModelResult, row: pd.Series) -> float:
    X = row[result.features].values.reshape(1, -1)
    return float(result.model.predict(X)[0])

