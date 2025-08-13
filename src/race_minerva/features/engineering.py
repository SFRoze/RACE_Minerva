from __future__ import annotations
from typing import Dict

import numpy as np
import pandas as pd

from ..data.schemas import SessionData


def build_feature_table(session: SessionData) -> pd.DataFrame:
    """Convert SessionData into a strategist-friendly per-lap feature table.

    Adds:
    - tire compound and age per lap
    - DRS usage fraction per lap from telemetry
    - average/max speed, average throttle, brake usage
    - rolling references (prev lap, rolling mean/min) within stint
    - flags for in/out laps
    """
    laps = pd.DataFrame([l.model_dump() for l in session.laps])
    if laps.empty:
        return laps

    # Ensure key columns exist
    for col in ["stint_number", "lap_number", "lap_time_s", "tire_compound", "tire_age_laps", "inlap", "outlap"]:
        if col not in laps.columns:
            laps[col] = np.nan if col.endswith("_s") or col.endswith("_laps") else None

    # Aggregate telemetry per lap
    tel = pd.DataFrame([t.model_dump() for t in session.telemetry])
    agg = None
    if not tel.empty:
        tel = tel.dropna(subset=["lap_number"])  # keep only rows with a lap
        # DRS fraction: mean of boolean drs
        tel["drs_val"] = tel["drs"].astype(float) if "drs" in tel.columns else 0.0
        # Brake on indicator
        if "brake" in tel.columns:
            tel["brake_on"] = (tel["brake"].fillna(0.0) > 0.05).astype(float)
        else:
            tel["brake_on"] = 0.0
        # Following fraction: distance to ahead < 100m
        if "dist_to_ahead_m" in tel.columns:
            tel["close_follow"] = (tel["dist_to_ahead_m"].fillna(np.inf) < 100.0).astype(float)
        else:
            tel["close_follow"] = 0.0
        # Aggregations per lap
        agg = tel.groupby("lap_number").agg(
            drs_frac=("drs_val", "mean"),
            avg_speed_kph=("speed_kph", "mean"),
            max_speed_kph=("speed_kph", "max"),
            avg_throttle=("throttle", "mean"),
            brake_frac=("brake_on", "mean"),
            close_frac=("close_follow", "mean"),
            avg_gear=("gear", "mean"),
            avg_rpm=("rpm", "mean"),
            samples=("timestamp", "count"),
        ).reset_index()

    # Base per-lap features
    laps = laps.sort_values(["stint_number", "lap_number"]).reset_index(drop=True)
    # Rolling references per stint
    laps["lap_time_prev_s"] = laps.groupby("stint_number")["lap_time_s"].shift(1)
    laps["lap_time_roll5_s"] = laps.groupby("stint_number")["lap_time_s"].transform(lambda s: s.rolling(5, min_periods=1).mean())
    laps["lap_time_roll5_min_s"] = laps.groupby("stint_number")["lap_time_s"].transform(lambda s: s.rolling(5, min_periods=1).min())
    laps["delta_prev_s"] = laps["lap_time_s"] - laps["lap_time_prev_s"]
    laps["delta_roll5_min_s"] = laps["lap_time_s"] - laps["lap_time_roll5_min_s"]

    # Clean air flags base
    laps["is_inlap"] = laps["inlap"].fillna(False).astype(bool)
    laps["is_outlap"] = laps["outlap"].fillna(False).astype(bool)

    # Join telemetry aggregates
    if agg is not None:
        laps = laps.merge(agg, on="lap_number", how="left")

    # Enriched clean-air: not in/out lap and little close-following
    if "close_frac" in laps.columns:
        laps["is_clean_air"] = (~(laps["is_inlap"] | laps["is_outlap"])) & (laps["close_frac"].fillna(0.0) < 0.2)
    else:
        laps["is_clean_air"] = ~(laps["is_inlap"] | laps["is_outlap"])  # fallback

    # Ensure consistent dtypes
    for c in ["drs_frac", "avg_speed_kph", "max_speed_kph", "avg_throttle", "brake_frac", "avg_gear", "avg_rpm", "samples"]:
        if c in laps.columns:
            laps[c] = laps[c].astype(float)

    return laps

