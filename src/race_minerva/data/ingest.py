from __future__ import annotations
from pathlib import Path
from typing import Optional, Any

import math
import pandas as pd
from pydantic import ValidationError

from .schemas import TelemetryPoint, LapSummary, PitStop, WeatherPoint, SessionData


def _read_csv_if_exists(path: Path) -> Optional[pd.DataFrame]:
    if path.exists():
        df = pd.read_csv(path)
        return df
    return None


def _nan_to_none(v: Any) -> Any:
    # Convert NaN-like values to None for Pydantic Optional fields
    try:
        if v is None:
            return None
        if isinstance(v, float) and math.isnan(v):
            return None
        if isinstance(v, str) and v == "":
            return None
    except Exception:
        pass
    return v


def _clean_row(row: dict[str, Any]) -> dict[str, Any]:
    return {k: _nan_to_none(v) for k, v in row.items()}


def _clean_telemetry_row(row: dict[str, Any]) -> dict[str, Any]:
    r = _clean_row(row)
    # Coerce booleans and numerics where reasonable
    if "drs" in r and isinstance(r["drs"], str):
        r["drs"] = r["drs"].strip().lower() in ("1", "true", "t", "yes", "y")
    # Normalize throttle to 0..1 if values look like 0..100
    if "throttle" in r and isinstance(r["throttle"], (int, float)):
        thr = r["throttle"]
        if thr is not None and thr > 1.5:
            r["throttle"] = float(thr) / 100.0
    return r


def load_session_from_folder(folder: str | Path) -> SessionData:
    folder = Path(folder)
    tel_df = _read_csv_if_exists(folder / "telemetry.csv")
    laps_df = _read_csv_if_exists(folder / "laps.csv")
    pits_df = _read_csv_if_exists(folder / "pitstops.csv")
    wx_df = _read_csv_if_exists(folder / "weather.csv")

    telemetry = []
    if tel_df is not None:
        for row in tel_df.to_dict(orient="records"):
            try:
                telemetry.append(TelemetryPoint(**_clean_telemetry_row(row)))
            except ValidationError:
                # skip invalid rows for now; log in future
                continue

    laps = []
    if laps_df is not None:
        for row in laps_df.to_dict(orient="records"):
            try:
                laps.append(LapSummary(**_clean_row(row)))
            except ValidationError:
                continue

    pitstops = []
    if pits_df is not None:
        for row in pits_df.to_dict(orient="records"):
            try:
                pitstops.append(PitStop(**_clean_row(row)))
            except ValidationError:
                continue

    weather = []
    if wx_df is not None:
        for row in wx_df.to_dict(orient="records"):
            try:
                weather.append(WeatherPoint(**_clean_row(row)))
            except ValidationError:
                continue

    return SessionData(telemetry=telemetry, laps=laps, pitstops=pitstops, weather=weather)

